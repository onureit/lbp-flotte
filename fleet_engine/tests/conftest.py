from pathlib import Path

import pytest

from fleet.config import load_config
from fleet.load import load_assignments, load_drivers, load_vehicles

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
