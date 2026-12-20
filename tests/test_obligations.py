from datetime import date, timedelta

import pandas as pd
import pytest

from fleet.obligations import build_obligations

# Computed from the calendar, independently of the engine.
WORKING_DAYS = [
    day
    for day in (date(2027, 2, 1) + timedelta(days=offset) for offset in range(21))
    if day.isoweekday() != 7
]
NO_WAIVERS = pd.DataFrame({"driver_code": [], "date": [], "waived": pd.Series(dtype=bool)})


@pytest.fixture(scope="module")
def obligations(drivers, vehicles, assignments, waivers, config):
    return build_obligations(drivers, vehicles, assignments, waivers, config)


def due(obligations, driver_code):
    rows = obligations[obligations["driver_code"] == driver_code]
    return rows[rows["amount_due"] > 0]


def test_one_row_per_driver_and_day(obligations):
    assert len(obligations) == 22 * 21
    assert not obligations.duplicated(["driver_code", "date"]).any()


def test_full_period_totals(obligations):
    assert len(WORKING_DAYS) == 18
    economy, comfort = due(obligations, "LBP-01"), due(obligations, "LBP-07")
    assert economy["date"].tolist() == WORKING_DAYS
    assert economy["amount_due"].sum() == len(WORKING_DAYS) * 11000
    assert comfort["amount_due"].sum() == len(WORKING_DAYS) * 14000


@pytest.mark.parametrize(
    "driver_code, first, last",
    [
        ("LBP-09", date(2027, 2, 1), date(2027, 2, 10)),
        ("LBP-21", date(2027, 2, 12), date(2027, 2, 20)),
        ("LBP-22", date(2027, 2, 8), date(2027, 2, 20)),
    ],
)
def test_drivers_who_join_or_leave(driver_code, first, last, obligations):
    expected = [day for day in WORKING_DAYS if first <= day <= last]
    assert due(obligations, driver_code)["date"].tolist() == expected


def test_waived_days_are_zero(obligations):
    waived = obligations[obligations["reason_zero"] == "waived"]
    assert waived["amount_due"].sum() == 0
    assert waived["driver_code"].value_counts().to_dict() == {"LBP-08": 3, "LBP-15": 2}


def test_reason_is_given_exactly_when_nothing_is_due(obligations):
    assert ((obligations["amount_due"] == 0) == (obligations["reason_zero"] != "")).all()
    assert set(obligations["reason_zero"]) == {"", "sunday", "not_active", "waived"}


def test_holiday_from_config(drivers, vehicles, assignments, config):
    holiday = date(2027, 2, 10)
    changed = config | {"non_payable_dates": [holiday]}
    obligations = build_obligations(drivers, vehicles, assignments, NO_WAIVERS, changed)
    on_holiday = obligations[obligations["date"] == holiday]
    assert on_holiday["amount_due"].sum() == 0
    assert (on_holiday["reason_zero"] == "holiday").sum() == 21
