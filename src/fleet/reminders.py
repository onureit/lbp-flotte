"""Prepare the payment reminder messages to drivers, in French, with an English translation. Nothing is sent."""

from pathlib import Path

import pandas as pd

from fleet import english, french

REMINDER_COLUMNS = ["driver_code", "name", "phone", "tone", "message", "message_en", "status"]
FORMER_DRIVER_TONE = "ancien_chauffeur"
STATUS_DRAFT = "draft"
STATUS_ON_HOLD = "à vérifier avant envoi"


def choose_tone(days_behind: float, driver_status: str, config: dict) -> str:
    """Return the template name: the firmest tone whose threshold is reached."""
    if driver_status == "left":
        return FORMER_DRIVER_TONE
    thresholds = config["reminders"]["tone_from_days_behind"]
    reached = {tone: days for tone, days in thresholds.items() if days_behind >= days}
    return max(reached, key=reached.get)


def load_template(templates_dir: Path, tone: str) -> str:
    """Read the text of one tone."""
    return (templates_dir / f"{tone}.txt").read_text(encoding="utf-8").strip()


def write_message(balance, template: str, formats) -> str:
    """Fill a template from one row of the balances. `formats` is the module french or english."""
    return template.format(
        name=balance.name,
        driver_code=balance.driver_code,
        amount=formats.format_xof(balance.balance),
        days=formats.format_days(balance.days_behind),
        oldest_date=formats.format_date(balance.oldest_unpaid_date),
    )


def build_reminders(
    balances: pd.DataFrame,
    drivers: pd.DataFrame,
    flags: pd.DataFrame,
    templates_dir: Path,
    config: dict,
) -> pd.DataFrame:
    """Return one draft per driver who owes money, largest debt first."""
    phones = drivers.set_index("driver_code")["phone"]
    disputed = flags["type"].isin(config["reminders"]["hold_flag_types"])
    on_hold = set(flags.loc[disputed, "driver_code"])
    owing = balances[balances["balance"] > 0].sort_values(
        ["balance", "driver_code"], ascending=[False, True]
    )
    rows = []
    for balance in owing.itertuples():
        tone = choose_tone(balance.days_behind, balance.status, config)
        message = write_message(balance, load_template(templates_dir / "fr", tone), french)
        message_en = write_message(balance, load_template(templates_dir / "en", tone), english)
        status = STATUS_ON_HOLD if balance.driver_code in on_hold else STATUS_DRAFT
        phone = phones[balance.driver_code]
        rows.append(
            (balance.driver_code, balance.name, phone, tone, message, message_en, status)
        )
    return pd.DataFrame(rows, columns=REMINDER_COLUMNS)
