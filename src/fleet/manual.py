"""Record the decisions of the ops team in data/manual."""

import csv
from pathlib import Path


def append_row(path: Path, row: list[str]) -> None:
    """Add one line at the end of a manual CSV file."""
    with path.open("a", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerow(row)


def assign_payment(manual_dir: Path, txn_id: str, driver_code: str, reason: str) -> None:
    """Assign one Wave payment to a driver."""
    if not reason.strip():
        raise ValueError("A correction needs a reason")
    append_row(manual_dir / "wave_corrections.csv", [txn_id, driver_code, reason.strip()])


def resolve_flag(manual_dir: Path, flag_id: str, resolution: str) -> None:
    """Close one flag with a note on what was done."""
    if not resolution.strip():
        raise ValueError("A resolved flag needs a note")
    append_row(manual_dir / "flag_resolutions.csv", [flag_id, resolution.strip()])
