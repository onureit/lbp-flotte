"""List the amounts due per driver and per day."""

from datetime import date

import pandas as pd

from fleet.normalize import active_days, daily_rate_for, days_between, driver_vehicle_on

OBLIGATION_COLUMNS = ["driver_code", "vehicle_code", "date", "amount_due", "reason_zero"]


def is_payable_weekday(day: date, config: dict) -> bool:
    """Return whether the fleet expects payments on that day of the week."""
    return day.strftime("%A").lower() in config["payable_weekdays"]


def is_payable_day(day: date, config: dict) -> bool:
    """Return whether the fleet expects a payment that day."""
    return is_payable_weekday(day, config) and day not in config["non_payable_dates"]


def reason_for_zero(day: date, is_active: bool, is_waived: bool, config: dict) -> str:
    """Return why nothing is due that day, or an empty text if the daily rate is due."""
    if not is_active:
        return "not_active"
    if not is_payable_weekday(day, config):
        return "sunday"
    if not is_payable_day(day, config):
        return "holiday"
    return "waived" if is_waived else ""


def build_obligations(
    drivers: pd.DataFrame,
    vehicles: pd.DataFrame,
    assignments: pd.DataFrame,
    waivers: pd.DataFrame,
    config: dict,
) -> pd.DataFrame:
    """Return one row per driver and per day of the period with the amount due."""
    waived = waivers[waivers["waived"]]
    waived_days = set(zip(waived["driver_code"], waived["date"]))
    rows = []
    for driver in drivers["driver_code"]:
        active = set(active_days(driver, drivers, config))
        for day in days_between(config["period_start"], config["period_end"]):
            reason = reason_for_zero(day, day in active, (driver, day) in waived_days, config)
            amount = 0 if reason else daily_rate_for(driver, day, assignments, vehicles, config)
            vehicle = driver_vehicle_on(driver, day, assignments)
            rows.append((driver, vehicle, day, amount, reason))
    return pd.DataFrame(rows, columns=OBLIGATION_COLUMNS)
