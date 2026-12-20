"""Read the raw input files and check that they have the expected columns."""

from pathlib import Path

import pandas as pd

from fleet.normalize import normalize_phone, parse_date


def read_csv(path: Path, columns: list[str]) -> pd.DataFrame:
    """Read a CSV as text, keeping only the given columns. Fail if one is absent."""
    table = pd.read_csv(path, dtype=str)
    missing = [column for column in columns if column not in table.columns]
    if missing:
        raise ValueError(f"Missing columns in {path}: {', '.join(missing)}")
    return table[columns]


def check_unique(table: pd.DataFrame, column: str) -> None:
    """Fail if a value appears more than once in the column."""
    repeated = table.loc[table[column].duplicated(), column]
    if not repeated.empty:
        raise ValueError(f"Duplicate {column}: {', '.join(repeated)}")


def load_drivers(input_dir: Path, config: dict) -> pd.DataFrame:
    """Load drivers.csv with canonical phones, parsed dates and an `opening_balance` column."""
    balance_column = config["opening_balance_column"]
    drivers = read_csv(
        input_dir / "drivers.csv",
        [
            "driver_code",
            "full_name",
            "phone",
            "phone_2",
            "yango_driver_id",
            "contract_start",
            "contract_end",
            "status",
            balance_column,
        ],
    ).rename(columns={balance_column: "opening_balance"})
    check_unique(drivers, "driver_code")
    for column in ("phone", "phone_2"):
        drivers[column] = drivers[column].map(normalize_phone, na_action="ignore")
    for column in ("contract_start", "contract_end"):
        drivers[column] = drivers[column].map(parse_date, na_action="ignore")
    drivers["opening_balance"] = drivers["opening_balance"].astype(int)
    return drivers


def load_vehicles(input_dir: Path, config: dict) -> pd.DataFrame:
    """Load vehicles.csv. Fail if a daily rate differs from the one in the config."""
    vehicles = read_csv(
        input_dir / "vehicles.csv", ["vehicle_code", "plate", "category", "daily_rate_xof"]
    )
    check_unique(vehicles, "vehicle_code")
    check_unique(vehicles, "plate")
    vehicles["daily_rate_xof"] = vehicles["daily_rate_xof"].astype(int)
    different = vehicles["daily_rate_xof"] != vehicles["category"].map(config["daily_rate"])
    if different.any():
        codes = ", ".join(vehicles.loc[different, "vehicle_code"])
        raise ValueError(f"Daily rate in vehicles.csv differs from config.yaml for: {codes}")
    return vehicles


def load_assignments(input_dir: Path) -> pd.DataFrame:
    """Load vehicle_assignments.csv with parsed dates. No `assigned_to` means still assigned."""
    assignments = read_csv(
        input_dir / "vehicle_assignments.csv",
        ["vehicle_code", "driver_code", "assigned_from", "assigned_to"],
    )
    for column in ("assigned_from", "assigned_to"):
        assignments[column] = assignments[column].map(parse_date, na_action="ignore")
    return assignments
