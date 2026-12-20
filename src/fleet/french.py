"""Write amounts, dates and durations the French way."""

from datetime import date

WEEKDAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")


def format_xof(amount: int) -> str:
    """Return 11000 as '11 000'."""
    return f"{amount:,}".replace(",", " ")


def format_date(day: date) -> str:
    """Return a date as 20/02/2027."""
    return day.strftime("%d/%m/%Y")


def format_weekday(day: date) -> str:
    """Return a date as 'samedi 20/02/2027'."""
    return f"{WEEKDAYS[day.weekday()]} {format_date(day)}"


def format_days(days: float) -> str:
    """Return a number of days as '6,2 jours', or 'moins d'un jour'."""
    if days < 1:
        return "moins d'un jour"
    number = f"{days:.1f}".replace(".", ",").removesuffix(",0")
    return f"{number} jour" if days < 2 else f"{number} jours"
