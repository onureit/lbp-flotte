"""Decide which days of downtime or absence are waived, per driver and per day."""

from datetime import date, timedelta

import pandas as pd

from fleet.normalize import driver_vehicle_on
from fleet.obligations import is_payable_day

WAIVER_COLUMNS = ["vehicle_code", "driver_code", "date", "waived", "reason", "evidence"]
UNVERIFIED_FLAG = "FLAG UNVERIFIED_DOWNTIME"


def check_reasons(events: pd.DataFrame, config: dict) -> None:
    """Fail if a reason is not listed in the config."""
    downtime = config["downtime"]
    unknown = set(events["reason"]) - set(
        downtime["waivable_reasons"] + downtime["non_waivable_reasons"]
    )
    if unknown:
        raise ValueError(f"Unknown downtime reasons: {sorted(unknown)}")


def resolve_downtime(log: pd.DataFrame, decisions: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Join each log entry with its decision and fill in the missing end dates."""
    unpaired = set(log["event_id"]) ^ set(decisions["event_id"])
    if unpaired:
        raise ValueError(f"Downtime entries without exactly one decision: {sorted(unpaired)}")
    check_reasons(decisions, config)
    downtime = log.merge(decisions, on="event_id", suffixes=("", "_decided"))
    for event in downtime.itertuples():
        if pd.isna(event.end_date) == pd.isna(event.end_date_decided):
            raise ValueError(f"{event.event_id} needs one end date, in the log or in the decision")
    downtime["end_date"] = downtime["end_date"].fillna(downtime["end_date_decided"])
    return downtime.drop(columns="end_date_decided")


def days_between(first: date, last: date) -> list[date]:
    """Return every day from first to last, both included."""
    if last < first:
        raise ValueError(f"End date {last} is before start date {first}")
    return [first + timedelta(days=offset) for offset in range((last - first).days + 1)]


def decide_downtime_day(event, day: date, trips: int, config: dict) -> tuple[bool, str]:
    """Return (waived, explanation) for one day of vehicle downtime."""
    if not is_payable_day(day, config):
        return False, "Nothing is due that day"
    if event.reason not in config["downtime"]["waivable_reasons"]:
        return False, "Reason is not waivable"
    if not event.full_day and not config["downtime"]["waive_partial_days"]:
        return False, f"Partial day, {trips} Yango trips"
    if not event.verified:
        return trips == 0, f"{UNVERIFIED_FLAG}: {trips} Yango trips"
    return True, "Full day outside the driver's control"


def downtime_waivers(
    downtime: pd.DataFrame, assignments: pd.DataFrame, trips: dict[tuple, int], config: dict
) -> list[tuple]:
    """Return one row per day of vehicle downtime, for the driver assigned that day."""
    drivers = assignments["driver_code"].unique()
    rows = []
    for event in downtime.itertuples():
        for day in days_between(event.start_date, event.end_date):
            day_trips = trips.get((event.vehicle_code, day), 0)
            waived, explanation = decide_downtime_day(event, day, day_trips, config)
            evidence = f"{event.event_id}. {explanation}. {event.evidence}"
            for driver in drivers:
                if driver_vehicle_on(driver, day, assignments) == event.vehicle_code:
                    rows.append((event.vehicle_code, driver, day, waived, event.reason, evidence))
    return rows


def absence_waivers(absences: pd.DataFrame, assignments: pd.DataFrame, config: dict) -> list[tuple]:
    """Return one row per day of driver absence. Absences are personal and never waived."""
    check_reasons(absences, config)
    waivable = set(absences["reason"]) & set(config["downtime"]["waivable_reasons"])
    if waivable:
        raise ValueError(f"Absences cannot have a waivable reason: {sorted(waivable)}")
    return [
        (
            driver_vehicle_on(absence.driver_code, day, assignments),
            absence.driver_code,
            day,
            False,
            absence.reason,
            f"{absence.event_id}. Reason is not waivable. {absence.evidence}",
        )
        for absence in absences.itertuples()
        for day in days_between(absence.start_date, absence.end_date)
    ]


def build_waivers(
    downtime: pd.DataFrame,
    absences: pd.DataFrame,
    assignments: pd.DataFrame,
    trips: dict[tuple, int],
    config: dict,
) -> pd.DataFrame:
    """Return the decision for every driver-day of downtime or absence."""
    rows = downtime_waivers(downtime, assignments, trips, config)
    rows += absence_waivers(absences, assignments, config)
    waivers = pd.DataFrame(rows, columns=WAIVER_COLUMNS)
    repeated = waivers[waivers.duplicated(["driver_code", "date"])]
    if not repeated.empty:
        raise ValueError(f"Several events on the same driver-day: {repeated['evidence'].tolist()}")
    return waivers.sort_values(["date", "driver_code"])
