"""Turn WhatsApp messages into cash payment events and payment claims."""

import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from fleet.normalize import extract_driver_code, fold_text, parse_timestamp

MESSAGE_START = re.compile(r"(\d{2}/\d{2}/\d{4}, \d{2}:\d{2}) - (.*)")
AMOUNT = r"(?:\d{1,3}(?:\s\d{3})+|\d{4,}|\d+\s?k\b)"

CASH_COLUMNS = ["event_id", "timestamp", "driver_code", "amount", "status", "note", "message"]
CLAIM_COLUMNS = ["event_id", "timestamp", "driver_code", "amount", "claimed_date", "message"]


def read_messages(path: Path) -> pd.DataFrame:
    """Read the export into one row per message. Lines without a date continue the message."""
    messages = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        start = MESSAGE_START.fullmatch(line)
        if start:
            sender, separator, text = start.group(2).partition(": ")
            if separator:
                messages.append([parse_timestamp(start.group(1)), sender, text])
        elif messages:
            messages[-1][2] += f"\n{line}"
        elif line.strip():
            raise ValueError(f"Not a WhatsApp export, first line is: {line!r}")
    return pd.DataFrame(messages, columns=["timestamp", "sender", "text"])


def parse_amount(text: str) -> int | None:
    """Return the only amount in a text, or None. 'pas 22 000' (not 22 000) is ignored."""
    kept = re.sub(rf"\bpas\s+{AMOUNT}", "", text, flags=re.IGNORECASE)
    amounts = set()
    for raw in re.findall(AMOUNT, kept, flags=re.IGNORECASE):
        digits = int(re.sub(r"\D", "", raw))
        amounts.add(digits * 1000 if raw.lower().endswith("k") else digits)
    return amounts.pop() if len(amounts) == 1 else None


def find_driver(text: str, drivers: pd.DataFrame, code_regex: str) -> str | None:
    """Return the only driver named in a text, by code or by surname, or None."""
    code = extract_driver_code(text, code_regex)
    if code is not None:
        return code if code in set(drivers["driver_code"]) else None
    folded = fold_text(text)
    named = [
        driver.driver_code
        for driver in drivers.itertuples()
        if re.search(rf"\b{re.escape(fold_text(driver.full_name.split()[0]))}\b", folded)
    ]
    return named[0] if len(named) == 1 else None


def cash_event_status(event: dict, config: dict) -> tuple[str, str]:
    """Return (status, note) for one message from the cash desk."""
    if event["driver_code"] is None or event["amount"] is None:
        return "to_review", "Driver or amount is unclear"
    if not config["period_start"] <= event["timestamp"].date():
        return "excluded", "Before the period, already in the opening balance"
    if event["timestamp"] > config["report_cutoff"]:
        return "excluded", "After the report cutoff"
    return "approved", ""


def apply_cash_correction(events: list[dict], correction: dict) -> None:
    """Mark the cash event that a correction replaces: same driver, same day, latest one."""
    replaced = [
        event
        for event in events
        if event["status"] == "approved"
        and event["driver_code"] == correction["driver_code"]
        and event["timestamp"].date() == correction["timestamp"].date()
    ]
    if not replaced:
        correction["status"] = "to_review"
        correction["note"] = "Correction without an earlier payment to replace"
        return
    replaced[-1]["status"] = "superseded"
    replaced[-1]["note"] = f"Replaced by {correction['event_id']}"
    correction["note"] = f"Replaces {replaced[-1]['event_id']}"


def event_id(timestamp: datetime, position: int) -> str:
    """Return an ID that stays the same when a longer export is loaded."""
    return f"WA-{timestamp:%Y%m%d-%H%M}-{position}"


def cash_events(messages: pd.DataFrame, drivers: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Return one row per cash message. Only status `approved` counts as a payment."""
    rules = config["whatsapp"]
    from_cash_desk = messages[messages["sender"] == rules["cash_sender"]]
    positions = from_cash_desk.groupby("timestamp").cumcount() + 1
    events = []
    for message, position in zip(from_cash_desk.itertuples(), positions):
        event = {
            "event_id": event_id(message.timestamp, position),
            "timestamp": message.timestamp,
            "driver_code": find_driver(
                message.text, drivers, config["payments"]["driver_code_regex"]
            ),
            "amount": parse_amount(message.text),
            "message": message.text,
        }
        if event["driver_code"] is None and event["amount"] is None:
            continue
        event["status"], event["note"] = cash_event_status(event, config)
        is_correction = rules["correction_keyword"] in fold_text(message.text)
        if is_correction and event["status"] == "approved":
            apply_cash_correction(events, event)
        events.append(event)
    return pd.DataFrame(events, columns=CASH_COLUMNS).astype({"amount": "Int64"})


def payment_claims(messages: pd.DataFrame, drivers: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Return the payments that a driver says they made and that ops must verify."""
    rules = config["whatsapp"]
    claims = []
    for message in messages.itertuples():
        folded = fold_text(message.text)
        if message.sender == rules["cash_sender"] or rules["claim_keyword"] not in folded:
            continue
        days_back = 1 if re.search(r"\bhier\b", folded) else 0
        claims.append(
            {
                "event_id": event_id(message.timestamp, len(claims) + 1),
                "timestamp": message.timestamp,
                "driver_code": find_driver(
                    message.text, drivers, config["payments"]["driver_code_regex"]
                ),
                "amount": parse_amount(message.text),
                "claimed_date": message.timestamp.date() - timedelta(days=days_back),
                "message": message.text,
            }
        )
    return pd.DataFrame(claims, columns=CLAIM_COLUMNS).astype({"amount": "Int64"})
