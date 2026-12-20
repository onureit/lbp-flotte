from datetime import date

import pandas as pd
import pytest

from fleet.downtime import build_waivers, resolve_downtime
from fleet.load import (
    load_downtime_decisions,
    load_downtime_log,
    load_driver_absences,
    load_trips,
)
from fleet.normalize import vehicle_code_for
from fleet.obligations import is_payable_day

NO_ABSENCES = pd.DataFrame(columns=["event_id", "driver_code", "start_date", "end_date", "reason"])


@pytest.fixture(scope="module")
def log(input_dir, vehicles):
    return load_downtime_log(input_dir, vehicles)


@pytest.fixture(scope="module")
def decisions(input_dir):
    return load_downtime_decisions(input_dir.parent / "manual")


@pytest.fixture(scope="module")
def trips(input_dir, vehicles):
    return load_trips(input_dir, vehicles)


@pytest.fixture(scope="module")
def waivers(log, decisions, trips, input_dir, drivers, assignments, config):
    absences = load_driver_absences(input_dir.parent / "manual", drivers)
    return build_waivers(
        resolve_downtime(log, decisions, config), absences, assignments, trips, config
    )


def decide(assignments, config, trips=None, day=date(2027, 2, 9), **changes):
    """Return the waiver row for one invented day of downtime."""
    event = {
        "event_id": "DT-99",
        "vehicle_code": "V-01",
        "start_date": day,
        "end_date": day,
        "reason": "breakdown",
        "full_day": True,
        "verified": True,
        "evidence": "test",
    } | changes
    table = build_waivers(pd.DataFrame([event]), NO_ABSENCES, assignments, trips or {}, config)
    return table.iloc[0]


def test_only_these_days_are_waived(waivers):
    waived = waivers[waivers["waived"]]
    assert set(zip(waived["driver_code"], waived["date"])) == {
        ("LBP-15", date(2027, 2, 3)),
        ("LBP-15", date(2027, 2, 4)),
        ("LBP-08", date(2027, 2, 9)),
        ("LBP-08", date(2027, 2, 10)),
        ("LBP-08", date(2027, 2, 11)),
    }


def test_days_that_stay_due(waivers):
    refused = waivers[~waivers["waived"]]
    assert refused["driver_code"].value_counts().to_dict() == {
        "LBP-11": 6,
        "LBP-14": 3,
        "LBP-18": 3,
        "LBP-01": 1,
        "LBP-06": 1,
    }


def test_no_waived_day_has_yango_trips(waivers, trips):
    waived = waivers[waivers["waived"]]
    assert not set(zip(waived["vehicle_code"], waived["date"])) & set(trips)


def test_only_lbp_18_is_flagged_as_unverified(waivers):
    flagged = waivers[waivers["evidence"].str.contains("UNVERIFIED_DOWNTIME")]
    assert flagged["driver_code"].tolist() == ["LBP-18"] * 3


def test_plates_in_the_log_become_vehicle_codes(log):
    codes = log.set_index("event_id")["vehicle_code"]
    assert (codes["DT-02"], codes["DT-05"]) == ("V-15", "V-14")


def test_unknown_vehicle_is_rejected():
    with pytest.raises(ValueError, match="Unknown vehicle"):
        vehicle_code_for("0000 XX 01", {"4054 WK 01": "V-01"})


def test_full_verified_breakdown_is_waived(assignments, config):
    assert decide(assignments, config)["waived"]


@pytest.mark.parametrize(
    "changes",
    [
        {"full_day": False},
        {"reason": "driver_fault"},
        {"reason": "personal"},
        {"day": date(2027, 2, 14)},  # Sunday
    ],
)
def test_not_waived(changes, assignments, config):
    assert not decide(assignments, config, **changes)["waived"]


@pytest.mark.parametrize("day_trips, waived", [(1, False), (0, True)])
def test_unverified_downtime_depends_on_trips(day_trips, waived, assignments, config):
    day = date(2027, 2, 9)
    trips = {("V-01", day): day_trips}
    result = decide(assignments, config, trips=trips, day=day, verified=False)
    assert result["waived"] == waived
    assert "FLAG UNVERIFIED_DOWNTIME" in result["evidence"]


def test_downtime_goes_to_the_driver_assigned_that_day(assignments, config):
    on_tenth = decide(assignments, config, vehicle_code="V-09", day=date(2027, 2, 10))
    on_twelfth = decide(assignments, config, vehicle_code="V-09", day=date(2027, 2, 12))
    assert (on_tenth["driver_code"], on_twelfth["driver_code"]) == ("LBP-09", "LBP-21")


def test_entry_without_decision_is_rejected(log, decisions, config):
    with pytest.raises(ValueError, match="DT-06"):
        resolve_downtime(log, decisions[decisions["event_id"] != "DT-06"], config)


def test_missing_end_date_is_rejected(log, decisions, config):
    with pytest.raises(ValueError, match="DT-03 needs one end date"):
        resolve_downtime(log, decisions.assign(end_date=None), config)


def test_holiday_is_a_config_change(config):
    holiday = date(2027, 2, 10)
    assert is_payable_day(holiday, config)
    assert not is_payable_day(holiday, config | {"non_payable_dates": [holiday]})
