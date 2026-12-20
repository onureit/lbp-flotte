from datetime import date

import pytest

from fleet import english
from fleet.french import format_days, format_weekday, format_xof
from fleet.summary import last_working_day, render_summary


@pytest.fixture(scope="module")
def summary(results):
    return results["summary"]


def test_french_formats():
    assert format_xof(11000) == "11 000"
    assert format_xof(0) == "0"
    assert format_xof(-1234567) == "-1 234 567"
    assert format_weekday(date(2027, 2, 21)) == "dimanche 21/02/2027"
    assert [format_days(days) for days in (0.2, 1.2, 3.0, 6.2)] == [
        "moins d'un jour",
        "1,2 jour",
        "3 jours",
        "6,2 jours",
    ]


def test_english_formats():
    assert english.format_xof(11000) == "11,000"
    assert english.format_weekday(date(2027, 2, 1)) == "Monday 1 Feb 2027"
    assert [english.format_days(days) for days in (0.2, 1.0, 1.2, 6.2)] == [
        "less than a day",
        "1 day",
        "1.2 days",
        "6.2 days",
    ]


def test_actions_say_the_same_in_both_languages(summary):
    first = summary["actions"][0]
    assert first["text_fr"] == (
        "Koffi Arsène (LBP-09) doit 85 000 F. À faire : convenir d'un plan de remboursement."
    )
    assert first["text_en"] == (
        "Koffi Arsène (LBP-09) owes 85,000 F. To do: agree on a repayment plan."
    )


def test_collected(summary):
    assert summary["yesterday"] == {"date": date(2027, 2, 21), "wave": 0, "cash": 0}
    # Wave on 20/02 read from the raw export, 11 000 in cash from WhatsApp.
    assert summary["last_working_day"] == {"date": date(2027, 2, 20), "wave": 286000, "cash": 11000}


def test_last_working_day_skips_holidays(config):
    changed = config | {"non_payable_dates": [date(2027, 2, 20)]}
    assert last_working_day(date(2027, 2, 22), changed) == date(2027, 2, 19)


def test_debts(summary, results):
    assert (summary["total_owed"], summary["drivers_owing"]) == (321000, 9)
    assert [debt["driver_code"] for debt in summary["top_debts"]][:3] == ["LBP-09", "LBP-05", "LBP-11"]


def test_idle_vehicle(summary):
    assert summary["idle_vehicles"] == [
        {
            "vehicle": "V-11",
            "driver": "Koné Adama",
            "reason_fr": "chauffeur absent (raison personnelle)",
            "reason_en": "driver absent (personal reason)",
        }
    ]


def test_actions_are_sorted_and_grouped_by_driver(summary):
    severities = [action["severity"] for action in summary["actions"]]
    assert severities == sorted(severities, key=["high", "medium"].index)
    assert sum("LBP-18" in action["text_fr"] for action in summary["actions"]) == 1


def test_markdown(summary):
    text = render_summary(summary)
    assert text.startswith("# Point du lundi 22/02/2027")
    assert "**321 000 F** dus par **9 chauffeurs**" in text
    assert "| Koffi Arsène (LBP-09) | 85 000 | 7,7 jours |" in text
