"""Turn Wave transactions into driver payments, deposits and unmatched payments."""

import pandas as pd

from fleet.normalize import extract_driver_code

UNMATCHED = "UNMATCHED"
PAYMENT_COLUMNS = ["txn_id", "timestamp", "driver_code", "amount", "kind", "match_rule", "note"]
UNMATCHED_COLUMNS = [
    "txn_id",
    "timestamp",
    "amount",
    "kind",
    "counterparty_name",
    "counterparty_mobile",
    "payment_reason",
]


def check_wave(wave: pd.DataFrame, config: dict) -> None:
    """Fail on a type, status, sign or repeated ID that the rules do not cover."""
    known_types = config["payments"]["wave_credited_types"] + config["payments"]["wave_excluded_types"]
    unknown_types = set(wave["type"]) - set(known_types)
    if unknown_types:
        raise ValueError(f"Unknown Wave transaction types: {sorted(unknown_types)}")
    unknown_statuses = set(wave["status"]) - {"succeeded"}
    if unknown_statuses:
        raise ValueError(f"Unknown Wave statuses: {sorted(unknown_statuses)}")
    if (wave.loc[wave["type"] == "refund", "amount"] >= 0).any():
        raise ValueError("Wave refunds must be negative amounts")
    if (wave.loc[wave["type"] == "merchant_payment", "amount"] <= 0).any():
        raise ValueError("Wave merchant payments must be positive amounts")
    if wave.drop_duplicates()["transaction_id"].duplicated().any():
        raise ValueError("The same transaction_id appears with different contents")


def exclusion_note(transaction, is_duplicate: bool, config: dict) -> str | None:
    """Return why a transaction is not counted, or None if it counts."""
    if transaction.type in config["payments"]["wave_excluded_types"]:
        return f"Company cash movement ({transaction.type})"
    if is_duplicate:
        return "Duplicate export of the same transaction_id"
    if transaction.timestamp.date() < config["period_start"]:
        return "Before the period, already in the opening balance"
    if transaction.timestamp > config["report_cutoff"]:
        return "After the report cutoff"
    return None


def payment_kind(transaction, config: dict) -> str:
    """Return the kind of a transaction that counts: refund, deposit or daily."""
    if transaction.type == "refund":
        return "refund"
    if config["deposit"]["keyword"] in transaction.payment_reason.lower():
        return "deposit"
    return "daily"


def driver_by_phone(drivers: pd.DataFrame) -> dict[str, str]:
    """Return the lookup from phone and phone_2 to driver code."""
    main = dict(zip(drivers["phone"], drivers["driver_code"]))
    second = drivers.dropna(subset=["phone_2"])
    return main | dict(zip(second["phone_2"], second["driver_code"]))


def match_driver(
    transaction, phones: dict[str, str], aliases: dict[str, str], driver_codes: set, config: dict
) -> tuple[str | None, str, str]:
    """Return (driver code, rule that matched, note). Order: code, phone, alias, unmatched."""
    phone = transaction.counterparty_mobile
    code = extract_driver_code(transaction.payment_reason, config["payments"]["driver_code_regex"])
    note = ""
    if code in driver_codes:
        owner = phones.get(phone, aliases.get(phone))
        if owner not in (None, code):
            note = f"FLAG: code says {code} but the phone belongs to {owner}"
        return code, "code", note
    if code is not None:
        note = f"FLAG: {code} is not a known driver"
    if phone in phones:
        return phones[phone], "phone", note
    if phone in aliases:
        return aliases[phone], "alias", note
    return None, UNMATCHED, note


def apply_corrections(classified: pd.DataFrame, corrections: pd.DataFrame) -> pd.DataFrame:
    """Assign the corrected transactions to the driver a person chose for them."""
    corrected = classified.copy()
    for correction in corrections.itertuples():
        rows = (corrected["txn_id"] == correction.txn_id) & (corrected["kind"] != "excluded")
        if rows.sum() != 1:
            raise ValueError(f"Correction for {correction.txn_id} does not match one payment")
        corrected.loc[rows, ["driver_code", "match_rule", "note"]] = [
            correction.driver_code,
            "correction",
            "; ".join(
                filter(None, [*corrected.loc[rows, "note"], f"Corrected by hand: {correction.reason}"])
            ),
        ]
    return corrected


def classify_wave(
    wave: pd.DataFrame, drivers: pd.DataFrame, aliases: pd.DataFrame, config: dict
) -> pd.DataFrame:
    """Return every Wave row with its driver, kind, matching rule and note."""
    check_wave(wave, config)
    phones = driver_by_phone(drivers)
    alias_phones = dict(zip(aliases["payer_phone"], aliases["driver_code"]))
    driver_codes = set(drivers["driver_code"])

    results = []
    for transaction, is_duplicate in zip(wave.itertuples(), wave["transaction_id"].duplicated()):
        note = exclusion_note(transaction, is_duplicate, config)
        if note is not None:
            results.append((None, "excluded", "", note))
            continue
        driver_code, rule, note = match_driver(
            transaction, phones, alias_phones, driver_codes, config
        )
        results.append((driver_code, payment_kind(transaction, config), rule, note))

    classified = wave.rename(columns={"transaction_id": "txn_id"})
    classified[["driver_code", "kind", "match_rule", "note"]] = results
    return classified


def unmatched_payments(classified: pd.DataFrame) -> pd.DataFrame:
    """Return the payments that no rule could match."""
    return classified[classified["match_rule"] == UNMATCHED]
