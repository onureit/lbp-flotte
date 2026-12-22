from datetime import datetime

import pandas as pd
import pytest

from fleet.load import load_payer_aliases, load_wave, load_wave_corrections
from fleet.normalize import extract_driver_code
from fleet.wave import apply_corrections, classify_wave, unmatched_payments

NO_ALIASES = pd.DataFrame(columns=["payer_phone", "payer_name", "driver_code", "evidence"])
PHONE_LBP_01 = "+2250169823947"
PHONE_LBP_10_SECOND = "+2250513419398"
PHONE_UNKNOWN = "+2250700000000"


@pytest.fixture(scope="module")
def wave(input_dir, config):
    return load_wave(input_dir, config)


@pytest.fixture(scope="module")
def payments(wave, drivers, config):
    """The real export, with no alias approved."""
    return classify_wave(wave, drivers, NO_ALIASES, config)


@pytest.fixture(scope="module")
def final_payments(wave, drivers, config, input_dir):
    """The real export with the approved aliases and corrections."""
    manual_dir = input_dir.parent / "manual"
    classified = classify_wave(wave, drivers, load_payer_aliases(manual_dir, drivers), config)
    return apply_corrections(classified, load_wave_corrections(manual_dir, drivers))


def classify_one(drivers, config, aliases=NO_ALIASES, **changes):
    """Classify one invented transaction."""
    transaction = {
        "transaction_id": "T_TEST",
        "timestamp": datetime(2027, 2, 3, 18, 0),
        "type": "merchant_payment",
        "amount": 11000,
        "counterparty_name": "TEST",
        "counterparty_mobile": PHONE_LBP_01,
        "payment_reason": "",
        "status": "succeeded",
    } | changes
    return classify_wave(pd.DataFrame([transaction]), drivers, aliases, config).iloc[0]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("LBP-12", "LBP-12"),
        ("LBP07", "LBP-07"),
        ("LBP4", "LBP-04"),
        ("lbp-07", "LBP-07"),
        ("Lbp 7 samedi", "LBP-07"),
        ("LBP-19 Aka", "LBP-19"),
        ("pour Konan LBP-04", "LBP-04"),
        ("LBP-100", None),
        ("Aka", None),
        ("", None),
    ],
)
def test_extract_driver_code(text, expected, config):
    assert extract_driver_code(text, config["payments"]["driver_code_regex"]) == expected


def test_several_codes_are_rejected(config):
    with pytest.raises(ValueError, match="Several driver codes"):
        extract_driver_code("LBP-03 et LBP-04", config["payments"]["driver_code_regex"])


def test_code_wins_over_phone_and_is_flagged(drivers, config):
    result = classify_one(drivers, config, payment_reason="LBP-04")
    assert (result.driver_code, result.match_rule) == ("LBP-04", "code")
    assert result.note == "FLAG: code says LBP-04 but the phone belongs to LBP-01"


def test_second_phone_matches(drivers, config):
    result = classify_one(drivers, config, counterparty_mobile=PHONE_LBP_10_SECOND)
    assert (result.driver_code, result.match_rule) == ("LBP-10", "phone")


def test_unknown_code_is_flagged_and_phone_is_used(drivers, config):
    result = classify_one(drivers, config, payment_reason="LBP-99")
    assert (result.driver_code, result.match_rule) == ("LBP-01", "phone")
    assert result.note == "FLAG: LBP-99 is not a known driver"


def test_alias_matches_only_when_listed(drivers, config):
    aliases = pd.DataFrame([{"payer_phone": PHONE_UNKNOWN, "driver_code": "LBP-04"}])
    listed = classify_one(drivers, config, aliases, counterparty_mobile=PHONE_UNKNOWN)
    assert (listed.driver_code, listed.match_rule) == ("LBP-04", "alias")
    unlisted = classify_one(drivers, config, counterparty_mobile=PHONE_UNKNOWN)
    assert (unlisted.driver_code, unlisted.match_rule) == (None, "UNMATCHED")


@pytest.mark.parametrize(
    "timestamp, kind",
    [
        (datetime(2027, 1, 31, 23, 59), "excluded"),
        (datetime(2027, 2, 1, 0, 0), "daily"),
        (datetime(2027, 2, 22, 8, 0), "daily"),
        (datetime(2027, 2, 22, 8, 0, 1), "excluded"),
    ],
)
def test_only_the_reporting_window_counts(timestamp, kind, drivers, config):
    assert classify_one(drivers, config, timestamp=timestamp).kind == kind


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"type": "cashback"}, "Unknown Wave transaction types"),
        ({"status": "failed"}, "Unknown Wave statuses"),
        ({"type": "refund", "amount": 11000}, "refunds must be negative"),
        ({"amount": -11000}, "payments must be positive"),
    ],
)
def test_transactions_outside_the_rules_are_rejected(changes, message, drivers, config):
    with pytest.raises(ValueError, match=message):
        classify_one(drivers, config, **changes)


def test_alias_with_unknown_driver_is_rejected(tmp_path, drivers):
    (tmp_path / "payer_aliases.csv").write_text(
        "payer_phone,payer_name,driver_code,evidence\n+2250700000000,TEST,LBP-99,none\n"
    )
    with pytest.raises(ValueError, match="LBP-99"):
        load_payer_aliases(tmp_path, drivers)


def test_every_row_of_the_export_is_kept(payments):
    assert payments["kind"].value_counts().to_dict() == {
        "daily": 320,
        "excluded": 4,
        "deposit": 3,
        "refund": 1,
    }


def test_matching_without_aliases(payments):
    counted = payments[payments["kind"] != "excluded"]
    assert counted["match_rule"].value_counts().to_dict() == {
        "code": 277,
        "phone": 37,
        "UNMATCHED": 10,
    }


def test_only_one_payment_is_flagged(payments):
    flagged = payments[payments["note"].str.startswith("FLAG")]
    assert flagged["txn_id"].tolist() == ["T_CRE6V6FWZLUZ6W"]
    assert flagged["driver_code"].tolist() == ["LBP-03"]


def test_refund_and_duplicate_of_lbp_12(payments):
    received = payments[
        (payments["driver_code"] == "LBP-12") & payments["kind"].isin(["daily", "refund"])
    ]
    assert received["amount"].sum() == 18 * 14000


def test_deposits_are_separate(payments):
    deposits = payments[payments["kind"] == "deposit"].groupby("driver_code")["amount"].sum()
    assert deposits.to_dict() == {"LBP-21": 100000, "LBP-22": 100000}


def test_only_one_payment_stays_unmatched(final_payments):
    assert unmatched_payments(final_payments)["counterparty_name"].tolist() == ["TANOH EMMANUEL"]


def test_received_after_aliases_and_correction(final_payments):
    counted = final_payments[final_payments["kind"].isin(["daily", "refund"])]
    received = counted.groupby("driver_code")["amount"].sum()
    for driver_code in ("LBP-03", "LBP-04", "LBP-13", "LBP-19"):
        assert received[driver_code] == 18 * 11000
    assert received.sum() == 3819000


def test_correction_of_an_unknown_transaction_is_rejected(payments):
    corrections = pd.DataFrame([{"txn_id": "T_NONE", "driver_code": "LBP-01", "reason": "x"}])
    with pytest.raises(ValueError, match="T_NONE"):
        apply_corrections(payments, corrections)
