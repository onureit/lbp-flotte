"""Read the raw input files and check that they have the expected columns."""

from pathlib import Path

import pandas as pd

from fleet.normalize import (
    normalize_phone,
    parse_date,
    parse_timestamp,
    parse_yes_no,
    vehicle_code_by_plate,
    vehicle_code_for,
)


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


def check_known_drivers(table: pd.DataFrame, drivers: pd.DataFrame, file_name: str) -> None:
    """Fail if the table names a driver who is not in drivers.csv."""
    unknown = set(table["driver_code"]) - set(drivers["driver_code"])
    if unknown:
        raise ValueError(f"Unknown driver codes in {file_name}: {sorted(unknown)}")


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
        input_dir / "vehicles.csv",
        ["vehicle_code", "plate", "category", "daily_rate_xof", "insurance_valid_until"],
    )
    check_unique(vehicles, "vehicle_code")
    check_unique(vehicles, "plate")
    vehicles["daily_rate_xof"] = vehicles["daily_rate_xof"].astype(int)
    vehicles["insurance_valid_until"] = vehicles["insurance_valid_until"].map(parse_date)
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


def load_wave(input_dir: Path, config: dict) -> pd.DataFrame:
    """Load the Wave export with an `amount` column holding the amount to credit."""
    amount_column = config["payments"]["wave_credited_column"]
    wave = read_csv(
        input_dir / "wave_business_transactions.csv",
        [
            "transaction_id",
            "timestamp",
            "type",
            amount_column,
            "counterparty_name",
            "counterparty_mobile",
            "payment_reason",
            "status",
        ],
    ).rename(columns={amount_column: "amount"})
    wave["timestamp"] = wave["timestamp"].map(parse_timestamp)
    wave["amount"] = wave["amount"].astype(int)
    wave["counterparty_mobile"] = wave["counterparty_mobile"].map(
        normalize_phone, na_action="ignore"
    )
    wave["payment_reason"] = wave["payment_reason"].fillna("")
    return wave


def load_payer_aliases(manual_dir: Path, drivers: pd.DataFrame) -> pd.DataFrame:
    """Load the third parties who pay for a driver. Fail if a driver code is unknown."""
    aliases = read_csv(
        manual_dir / "payer_aliases.csv", ["payer_phone", "payer_name", "driver_code", "evidence"]
    )
    aliases["payer_phone"] = aliases["payer_phone"].map(normalize_phone)
    check_unique(aliases, "payer_phone")
    check_known_drivers(aliases, drivers, "payer_aliases.csv")
    return aliases


def load_wave_corrections(manual_dir: Path, drivers: pd.DataFrame) -> pd.DataFrame:
    """Load the transactions assigned to a driver by a person. Fail if a driver is unknown."""
    corrections = read_csv(
        manual_dir / "wave_corrections.csv", ["txn_id", "driver_code", "reason"]
    )
    check_unique(corrections, "txn_id")
    check_known_drivers(corrections, drivers, "wave_corrections.csv")
    return corrections


def load_downtime_log(input_dir: Path, vehicles: pd.DataFrame) -> pd.DataFrame:
    """Load downtime_log.csv with vehicle codes and parsed dates."""
    log = read_csv(
        input_dir / "downtime_log.csv",
        ["id", "vehicle", "date_debut", "date_fin", "commentaire"],
    ).rename(
        columns={
            "id": "event_id",
            "vehicle": "vehicle_code",
            "date_debut": "start_date",
            "date_fin": "end_date",
            "commentaire": "comment",
        }
    )
    check_unique(log, "event_id")
    log["comment"] = log["comment"].fillna("")
    code_by_plate = vehicle_code_by_plate(vehicles)
    log["vehicle_code"] = log["vehicle_code"].map(lambda ref: vehicle_code_for(ref, code_by_plate))
    for column in ("start_date", "end_date"):
        log[column] = log[column].map(parse_date, na_action="ignore")
    return log


def load_downtime_decisions(manual_dir: Path) -> pd.DataFrame:
    """Load how each downtime entry was read: reason, full day, verified, missing end date."""
    decisions = read_csv(
        manual_dir / "downtime_decisions.csv",
        ["event_id", "reason", "full_day", "verified", "end_date", "evidence"],
    )
    check_unique(decisions, "event_id")
    for column in ("full_day", "verified"):
        decisions[column] = decisions[column].map(parse_yes_no)
    decisions["end_date"] = decisions["end_date"].map(parse_date, na_action="ignore")
    return decisions


def load_driver_absences(manual_dir: Path, drivers: pd.DataFrame) -> pd.DataFrame:
    """Load driver absences known only from WhatsApp."""
    absences = read_csv(
        manual_dir / "driver_absences.csv",
        ["event_id", "driver_code", "start_date", "end_date", "reason", "evidence"],
    )
    check_unique(absences, "event_id")
    check_known_drivers(absences, drivers, "driver_absences.csv")
    for column in ("start_date", "end_date"):
        absences[column] = absences[column].map(parse_date)
    return absences


def load_trips(input_dir: Path, vehicles: pd.DataFrame) -> dict[tuple, int]:
    """Return the Yango trips per (vehicle code, date). A day without work is absent."""
    yango = read_csv(input_dir / "yango_daily_earnings.csv", ["date", "vehicle_plate", "trips"])
    code_by_plate = vehicle_code_by_plate(vehicles)
    codes = yango["vehicle_plate"].map(lambda plate: vehicle_code_for(plate, code_by_plate))
    return dict(zip(zip(codes, yango["date"].map(parse_date)), yango["trips"].astype(int)))


def load_low_confidence_assumptions(manual_dir: Path) -> pd.DataFrame:
    """Load the decisions of ASSUMPTIONS.md that a person should confirm."""
    assumptions = read_csv(
        manual_dir / "low_confidence_assumptions.csv",
        ["assumption_id", "driver_code", "date", "detail_fr", "detail_en"],
    )
    assumptions["date"] = assumptions["date"].map(parse_date)
    return assumptions


def load_flag_resolutions(manual_dir: Path) -> pd.DataFrame:
    """Load the flags that ops has dealt with."""
    return read_csv(manual_dir / "flag_resolutions.csv", ["flag_id", "resolution"])
