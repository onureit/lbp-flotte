"""Load the business rules from config.yaml."""

from pathlib import Path

import yaml

# None = plain value; a tuple lists the keys required inside that section.
REQUIRED_KEYS = {
    "period_start": None,
    "period_end": None,
    "report_cutoff": None,
    "timezone": None,
    "opening_balance_column": None,
    "currency": None,
    "daily_rate": ("Economy", "Comfort"),
    "payable_weekdays": None,
    "non_payable_dates": None,
    "payments": (
        "driver_code_regex",
        "wave_credited_types",
        "wave_excluded_types",
        "wave_credited_column",
        "allocation_order",
    ),
    "whatsapp": ("cash_sender", "correction_keyword", "claim_keyword"),
    "deposit": ("amount", "keyword"),
    "flags": (
        "overdue_medium_days",
        "overdue_high_days",
        "partial_payment_medium_count",
        "unpaid_driving_days",
        "unpaid_driving_high_days",
        "insurance_warning_days",
        "missing_document_keyword",
    ),
    "reminders": ("tone_from_days_behind", "hold_flag_types"),
    "downtime": ("waivable_reasons", "non_waivable_reasons", "waive_partial_days"),
}


def find_missing_keys(config: dict) -> list[str]:
    """Return the required keys that are absent or empty, as dotted paths."""
    missing = []
    for key, subkeys in REQUIRED_KEYS.items():
        if config.get(key) is None:
            missing.append(key)
            continue
        for subkey in subkeys or ():
            if config[key].get(subkey) is None:
                missing.append(f"{key}.{subkey}")
    return missing


def load_config(path: Path) -> dict:
    """Read config.yaml and raise ValueError if a required key is missing."""
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    missing = find_missing_keys(config)
    if missing:
        raise ValueError(f"Missing keys in {path}: {', '.join(missing)}")
    return config
