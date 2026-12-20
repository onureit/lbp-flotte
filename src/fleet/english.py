"""Write amounts, dates and durations the English way. Same functions as french.py."""

from datetime import date


def format_xof(amount: int) -> str:
    """Return 11000 as '11,000'."""
    return f"{amount:,}"


def format_date(day: date) -> str:
    """Return a date as '20 Feb 2027'."""
    return day.strftime("%d %b %Y").removeprefix("0")


def format_weekday(day: date) -> str:
    """Return a date as 'Saturday 20 Feb 2027'."""
    return f"{day.strftime('%A')} {format_date(day)}"


def format_days(days: float) -> str:
    """Return a number of days as '6.2 days', or 'less than a day'."""
    if days < 1:
        return "less than a day"
    number = f"{days:.1f}".removesuffix(".0")
    return f"{number} day" if number == "1" else f"{number} days"
