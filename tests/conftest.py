from pathlib import Path

import pytest

from fleet.config import load_config
from fleet.downtime import build_waivers, resolve_downtime
from fleet.load import (
    load_assignments,
    load_downtime_decisions,
    load_downtime_log,
    load_driver_absences,
    load_drivers,
    load_trips,
    load_vehicles,
)
from fleet.pipeline import compute

PROJECT_DIR = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def input_dir():
    return PROJECT_DIR / "data" / "input"


@pytest.fixture(scope="session")
def config():
    return load_config(PROJECT_DIR / "config.yaml")


@pytest.fixture(scope="session")
def drivers(input_dir, config):
    return load_drivers(input_dir, config)


@pytest.fixture(scope="session")
def vehicles(input_dir, config):
    return load_vehicles(input_dir, config)


@pytest.fixture(scope="session")
def assignments(input_dir):
    return load_assignments(input_dir)


@pytest.fixture(scope="session")
def log(input_dir, vehicles):
    return load_downtime_log(input_dir, vehicles)


@pytest.fixture(scope="session")
def decisions(input_dir):
    return load_downtime_decisions(input_dir.parent / "manual")


@pytest.fixture(scope="session")
def trips(input_dir, vehicles):
    return load_trips(input_dir, vehicles)


@pytest.fixture(scope="session")
def waivers(log, decisions, trips, input_dir, drivers, assignments, config):
    absences = load_driver_absences(input_dir.parent / "manual", drivers)
    return build_waivers(
        resolve_downtime(log, decisions, config), absences, assignments, trips, config
    )


@pytest.fixture(scope="session")
def results(input_dir, config):
    return compute(input_dir, input_dir.parent / "manual", config)
