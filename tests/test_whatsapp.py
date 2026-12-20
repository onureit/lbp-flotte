from datetime import date, datetime

import pandas as pd
import pytest

from fleet.whatsapp import cash_events, find_driver, parse_amount, payment_claims, read_messages

CASH_DESK = "Caisse Bureau"


@pytest.fixture(scope="module")
def messages(input_dir):
    return read_messages(input_dir / "whatsapp_ops_group_export.txt")


@pytest.fixture(scope="module")
def cash(messages, drivers, config):
    return cash_events(messages, drivers, config)


def cash_from(texts, drivers, config, day=10):
    """Return the cash events of invented cash desk messages, one per hour."""
    rows = [(datetime(2027, 2, day, 9 + i), CASH_DESK, text) for i, text in enumerate(texts)]
    table = pd.DataFrame(rows, columns=["timestamp", "sender", "text"])
    return cash_events(table, drivers, config)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Bamba Seydou a déposé 22 000 F en espèces (lundi + mardi)", 22000),
        ("Bamba 22k cash", 22000),
        ("Bamba a payé vingt-deux mille (22 000) en espèces", 22000),
        ("Correction : Bamba c'était 20 000, pas 22 000. Erreur de ma part", 20000),
        ("Bamba 11000", 11000),
        ("Bamba 11 000 ou 22 000", None),
        ("Bamba a payé", None),
    ],
)
def test_parse_amount(text, expected):
    assert parse_amount(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Bamba 11 000", "LBP-02"),
        ("TRAORE 11 000", "LBP-03"),
        ("LBP-05 11 000", "LBP-05"),
        ("Bamba et Ouattara 11 000", None),
        ("Inconnu 11 000", None),
    ],
)
def test_find_driver(text, expected, drivers, config):
    assert find_driver(text, drivers, config["payments"]["driver_code_regex"]) == expected


def test_every_message_is_read(messages):
    assert len(messages) == 27
    assert messages["sender"].nunique() == 3


def test_cash_total_of_lbp_02(cash):
    approved = cash[cash["status"] == "approved"]
    assert set(approved["driver_code"]) == {"LBP-02"}
    assert len(approved) == 9
    assert approved["amount"].sum() == 163000


def test_correction_replaces_the_first_message(cash):
    tenth = cash[cash["timestamp"].dt.date == date(2027, 2, 10)]
    assert tenth["amount"].tolist() == [22000, 20000]
    assert tenth["status"].tolist() == ["superseded", "approved"]


def test_unclear_cash_is_never_credited(drivers, config):
    events = cash_from(["Inconnu 11 000", "Bamba a payé", "Bonne journée"], drivers, config)
    assert events["status"].tolist() == ["to_review", "to_review"]


def test_correction_without_payment_goes_to_review(drivers, config):
    events = cash_from(["Correction : Bamba 20 000"], drivers, config)
    assert events["status"].tolist() == ["to_review"]


def test_cash_after_the_cutoff_is_excluded(drivers, config):
    assert cash_from(["Bamba 11 000"], drivers, config, day=22)["status"].tolist() == ["excluded"]


def test_claim_to_verify(messages, drivers, config):
    claims = payment_claims(messages, drivers, config)
    claim = claims.iloc[0]
    assert len(claims) == 1
    assert (claim.driver_code, claim.amount, claim.claimed_date) == (
        "LBP-05",
        11000,
        date(2027, 2, 17),
    )


def test_file_that_is_not_an_export_is_rejected(tmp_path):
    path = tmp_path / "x.txt"
    path.write_text("hello\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Not a WhatsApp export"):
        read_messages(path)
