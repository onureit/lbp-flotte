import re

import pytest

from fleet import english
from fleet.french import format_date, format_xof
from fleet.reminders import choose_tone


@pytest.fixture(scope="module")
def reminders(results):
    return results["reminders"].set_index("driver_code")


def test_one_draft_per_driver_who_owes(reminders, results):
    balances = results["balances"]
    assert set(reminders.index) == set(balances.loc[balances["balance"] > 0, "driver_code"])


def test_tones(reminders):
    assert reminders["tone"].to_dict() == {
        "LBP-09": "ancien_chauffeur",
        "LBP-05": "dernier_avertissement",
        "LBP-11": "dernier_avertissement",
        "LBP-14": "relance",
        "LBP-18": "relance",
        "LBP-16": "rappel_amical",
        "LBP-02": "rappel_amical",
        "LBP-21": "rappel_amical",
        "LBP-10": "rappel_amical",
    }


@pytest.mark.parametrize(
    "days, tone",
    [(0.1, "rappel_amical"), (2, "relance"), (4.9, "relance"), (5, "dernier_avertissement")],
)
def test_tone_thresholds(days, tone, config):
    assert choose_tone(days, "active", config) == tone


def test_disputed_drivers_are_on_hold(reminders):
    on_hold = reminders[reminders["status"] != "draft"]
    assert on_hold["status"].to_dict() == {
        "LBP-05": "à vérifier avant envoi",
        "LBP-18": "à vérifier avant envoi",
    }


def test_messages_use_the_balances(reminders, results):
    for row in results["balances"].itertuples():
        if row.balance <= 0:
            continue
        message = reminders.at[row.driver_code, "message"]
        assert f"{format_xof(row.balance)} F" in message
        assert format_date(row.oldest_unpaid_date) in message
        assert row.driver_code in message
        assert "Wave" in message and "Yopougon" in message
        assert not re.search(r"[{}]", message)


def test_english_translations_use_the_same_balances(reminders, results):
    balances = results["balances"].set_index("driver_code")
    for code, message in reminders["message_en"].items():
        assert f"{english.format_xof(balances.at[code, 'balance'])} F" in message
        assert english.format_date(balances.at[code, "oldest_unpaid_date"]) in message
        assert code in message
        assert not re.search(r"[{}]", message)
