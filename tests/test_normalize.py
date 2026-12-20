from datetime import date, datetime

import pandas as pd
import pytest

from fleet.normalize import (
    active_days,
    daily_rate_for,
    driver_vehicle_on,
    normalize_phone,
    parse_date,
    parse_timestamp,
    vehicle_code_by_plate,
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("01 69 82 39 47", "+2250169823947"),
        ("+225 0737438821", "+2250737438821"),
        ("0103506159", "+2250103506159"),
        ("225 01 91 83 65 64", "+2250191836564"),
        ("+225-07-59-48-21-63", "+2250759482163"),
        ("+2250143616643", "+2250143616643"),  # Wave
    ],
)
def test_normalize_phone(raw, expected):
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize("raw", ["", "07 59 48 21", "+33 0759482163", "2250143616643.0"])
def test_unknown_phone_is_rejected(raw):
    with pytest.raises(ValueError, match="Unknown phone format"):
        normalize_phone(raw)


def test_every_wave_phone_is_recognised(input_dir):
    wave = pd.read_csv(input_dir / "wave_business_transactions.csv", dtype=str)
    phones = wave["counterparty_mobile"].dropna()
    assert len(phones) == 327
    assert (phones.map(normalize_phone) == phones).all()


@pytest.mark.parametrize("raw", ["2027-02-09", "09/02/2027"])
def test_parse_date(raw):
    assert parse_date(raw) == date(2027, 2, 9)


@pytest.mark.parametrize("raw", ["2027-02-10T17:12:00Z", "10/02/2027, 17:12"])
def test_parse_timestamp(raw):
    assert parse_timestamp(raw) == datetime(2027, 2, 10, 17, 12)


@pytest.mark.parametrize("raw", ["", "09-02-2027", "02/13/2027", "9 février 2027"])
def test_unknown_date_is_rejected(raw):
    with pytest.raises(ValueError, match="Unknown date format"):
        parse_date(raw)


def test_every_date_in_the_downtime_log_is_parsed(input_dir):
    log = pd.read_csv(input_dir / "downtime_log.csv", dtype=str)
    days = [parse_date(raw) for raw in pd.concat([log["date_debut"], log["date_fin"].dropna()])]
    assert len(days) == 11
    assert min(days) == date(2027, 2, 3)
    assert max(days) == date(2027, 2, 19)


def test_vehicle_code_by_plate(vehicles):
    lookup = vehicle_code_by_plate(vehicles)
    assert len(lookup) == 21
    assert lookup["4626 CB 01"] == "V-15"
    assert lookup["2940 FK 01"] == "V-14"


@pytest.mark.parametrize(
    "driver_code, day, expected",
    [
        ("LBP-09", date(2027, 2, 10), "V-09"),
        ("LBP-09", date(2027, 2, 11), None),
        ("LBP-21", date(2027, 2, 11), None),
        ("LBP-21", date(2027, 2, 12), "V-09"),
        ("LBP-22", date(2027, 2, 7), None),
        ("LBP-22", date(2027, 2, 8), "V-21"),
        ("LBP-01", date(2027, 2, 21), "V-01"),
    ],
)
def test_driver_vehicle_on(driver_code, day, expected, assignments):
    assert driver_vehicle_on(driver_code, day, assignments) == expected


def test_overlapping_assignments_are_rejected(assignments):
    doubled = pd.concat([assignments, assignments])
    with pytest.raises(ValueError, match="several vehicles"):
        driver_vehicle_on("LBP-01", date(2027, 2, 1), doubled)


def test_daily_rate_for(assignments, vehicles, config):
    day = date(2027, 2, 12)
    assert daily_rate_for("LBP-21", day, assignments, vehicles, config) == 11000
    assert daily_rate_for("LBP-07", day, assignments, vehicles, config) == 14000


def test_daily_rate_without_vehicle_is_rejected(assignments, vehicles, config):
    with pytest.raises(ValueError, match="LBP-09 has no vehicle on 2027-02-11"):
        daily_rate_for("LBP-09", date(2027, 2, 11), assignments, vehicles, config)


@pytest.mark.parametrize(
    "driver_code, first, last, count",
    [
        ("LBP-01", date(2027, 2, 1), date(2027, 2, 21), 21),
        ("LBP-09", date(2027, 2, 1), date(2027, 2, 10), 10),
        ("LBP-21", date(2027, 2, 12), date(2027, 2, 21), 10),
        ("LBP-22", date(2027, 2, 8), date(2027, 2, 21), 14),
    ],
)
def test_active_days(driver_code, first, last, count, drivers, config):
    days = active_days(driver_code, drivers, config)
    assert (days[0], days[-1], len(days)) == (first, last, count)


def test_every_active_day_has_a_vehicle(drivers, assignments, config):
    for driver_code in drivers["driver_code"]:
        for day in active_days(driver_code, drivers, config):
            assert driver_vehicle_on(driver_code, day, assignments) is not None
