"""Convert phones, dates, plates and driver codes to one standard form, and look up driver facts by day."""

import re
import unicodedata
from datetime import date, datetime, timedelta

import pandas as pd

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y")
# Wave writes UTC ("Z"), WhatsApp writes local time. Abidjan is UTC+0 all year, so they match.
TIMESTAMP_FORMATS = ("%Y-%m-%dT%H:%M:%SZ", "%d/%m/%Y, %H:%M")


def normalize_phone(raw: str) -> str:
    """Return an Ivorian phone as +225 followed by its 10 local digits."""
    match = re.fullmatch(r"(?:\+?225)?(\d{10})", re.sub(r"[\s-]", "", raw))
    if match is None:
        raise ValueError(f"Unknown phone format: {raw!r}")
    return f"+225{match.group(1)}"


def parse_with_formats(raw: str, formats: tuple[str, ...]) -> datetime:
    """Parse text with the one format that fits it. Fail if none does."""
    for text_format in formats:
        try:
            return datetime.strptime(raw, text_format)
        except ValueError:
            continue
    raise ValueError(f"Unknown date format: {raw!r}")


def parse_date(raw: str) -> date:
    """Parse a date without a time (registers and downtime log)."""
    return parse_with_formats(raw, DATE_FORMATS).date()


def parse_timestamp(raw: str) -> datetime:
    """Parse a date with a time (Wave and WhatsApp), in Abidjan local time."""
    return parse_with_formats(raw, TIMESTAMP_FORMATS)


def fold_text(text: str) -> str:
    """Return text in lower case without accents, for comparisons."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).lower()


def extract_driver_code(text: str, regex: str) -> str | None:
    """Return the driver code written in a text as LBP-xx, or None. Fail if there are several.

    Letter case is ignored: lbp-07 and Lbp-07 are LBP-07.
    """
    codes = {f"LBP-{int(number):02d}" for number in re.findall(regex, text, flags=re.IGNORECASE)}
    if len(codes) > 1:
        raise ValueError(f"Several driver codes in {text!r}")
    return codes.pop() if codes else None


def vehicle_code_by_plate(vehicles: pd.DataFrame) -> dict[str, str]:
    """Return the lookup from plate to vehicle code."""
    return dict(zip(vehicles["plate"], vehicles["vehicle_code"]))


def vehicle_code_for(reference: str, code_by_plate: dict[str, str]) -> str:
    """Return the vehicle code for a reference that is either a code or a plate."""
    if reference in code_by_plate.values():
        return reference
    if reference in code_by_plate:
        return code_by_plate[reference]
    raise ValueError(f"Unknown vehicle: {reference!r}")


def parse_yes_no(raw: str) -> bool:
    """Parse the yes/no columns of the manual files."""
    if raw not in ("yes", "no"):
        raise ValueError(f"Expected yes or no, got {raw!r}")
    return raw == "yes"


def days_between(first: date, last: date) -> list[date]:
    """Return every day from first to last, both included."""
    if last < first:
        raise ValueError(f"End date {last} is before start date {first}")
    return [first + timedelta(days=offset) for offset in range((last - first).days + 1)]


def driver_vehicle_on(driver_code: str, day: date, assignments: pd.DataFrame) -> str | None:
    """Return the vehicle the driver had that day, or None. Both end dates are included."""
    codes = [
        row.vehicle_code
        for row in assignments.itertuples()
        if row.driver_code == driver_code
        and row.assigned_from <= day
        and (pd.isna(row.assigned_to) or day <= row.assigned_to)
    ]
    if len(codes) > 1:
        raise ValueError(f"{driver_code} has several vehicles on {day}: {', '.join(codes)}")
    return codes[0] if codes else None


def daily_rate_for(
    driver_code: str,
    day: date,
    assignments: pd.DataFrame,
    vehicles: pd.DataFrame,
    config: dict,
) -> int:
    """Return the daily rate for the category of the vehicle assigned that day."""
    vehicle_code = driver_vehicle_on(driver_code, day, assignments)
    if vehicle_code is None:
        raise ValueError(f"{driver_code} has no vehicle on {day}")
    category = vehicles.set_index("vehicle_code").at[vehicle_code, "category"]
    return config["daily_rate"][category]


def active_days(driver_code: str, drivers: pd.DataFrame, config: dict) -> list[date]:
    """Return every calendar day, Sundays included, the driver was under contract in the period."""
    driver = drivers.set_index("driver_code").loc[driver_code]
    first = max(driver["contract_start"], config["period_start"])
    last = config["period_end"]
    if not pd.isna(driver["contract_end"]):
        last = min(driver["contract_end"], last)
    return [] if last < first else days_between(first, last)
