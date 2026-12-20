"""List the amounts due per driver and per day."""

from datetime import date


def is_payable_day(day: date, config: dict) -> bool:
    """Return whether the fleet expects a payment that day."""
    weekday = day.strftime("%A").lower()
    return weekday in config["payable_weekdays"] and day not in config["non_payable_dates"]
