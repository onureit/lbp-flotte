import pandas as pd
import pytest

from fleet.load import load_vehicles


def test_drivers_are_loaded(drivers):
    assert len(drivers) == 22
    assert drivers["opening_balance"].sum() == 85000
    assert drivers["phone"].str.fullmatch(r"\+225\d{10}").all()


def test_driver_with_two_phones(drivers):
    driver = drivers.set_index("driver_code").loc["LBP-10"]
    assert driver["phone"] == "+2250719240487"
    assert driver["phone_2"] == "+2250513419398"
    assert drivers["phone_2"].notna().sum() == 1


def test_no_phone_is_shared_between_drivers(drivers):
    phones = pd.concat([drivers["phone"], drivers["phone_2"].dropna()])
    assert phones.is_unique


def test_every_assignment_refers_to_a_known_driver_and_vehicle(assignments, drivers, vehicles):
    assert set(assignments["driver_code"]) == set(drivers["driver_code"])
    assert set(assignments["vehicle_code"]) == set(vehicles["vehicle_code"])


def test_rate_that_differs_from_config_is_rejected(input_dir, config):
    changed = config | {"daily_rate": {"Economy": 11000, "Comfort": 15000}}
    with pytest.raises(ValueError, match="V-07, V-12, V-20"):
        load_vehicles(input_dir, changed)


def test_missing_column_is_rejected(tmp_path, config):
    (tmp_path / "vehicles.csv").write_text("vehicle_code,plate\nV-01,4054 WK 01\n")
    with pytest.raises(ValueError, match="category, daily_rate_xof"):
        load_vehicles(tmp_path, config)
