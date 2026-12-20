from datetime import date, timedelta

import pandas as pd
import pytest

from fleet.flags import build_flag_table, claim_flags, document_flags, open_flags, unpaid_driving_runs


@pytest.fixture(scope="module")
def flags(results):
    return results["flags"]


def subjects(flags, flag_type):
    """Return {driver: severity} for one type of flag."""
    chosen = flags[flags["type"] == flag_type]
    return dict(zip(chosen["driver_code"], chosen["severity"]))


def test_debts(flags):
    assert subjects(flags, "OVERDUE") == {
        "LBP-05": "high",
        "LBP-11": "high",
        "LBP-14": "high",
        "LBP-18": "high",
        "LBP-02": "medium",
        "LBP-16": "medium",
        "LBP-10": "low",
        "LBP-21": "low",
    }
    assert subjects(flags, "LEFT_WITH_DEBT") == {"LBP-09": "high"}


def test_partial_payments(flags):
    assert subjects(flags, "PARTIAL_PAYMENT") == {
        "LBP-05": "medium",
        "LBP-09": "low",
        "LBP-10": "low",
        "LBP-21": "low",
    }
    lbp_05 = flags[flags["id"].str.startswith("PARTIAL_PAYMENT-LBP-05")].iloc[0]
    assert lbp_05.detail_fr.startswith("17 versement(s) incomplet(s) : il manque 51 000 F")


def test_driving_without_paying(flags):
    assert subjects(flags, "NO_PAYMENT_WHILE_DRIVING") == {"LBP-18": "high", "LBP-09": "medium"}


def test_single_cases(flags):
    assert subjects(flags, "UNVERIFIED_CLAIM") == {"LBP-05": "medium"}
    assert subjects(flags, "UNVERIFIED_DOWNTIME") == {"LBP-18": "high"}
    assert subjects(flags, "CODE_PHONE_CONFLICT") == {"LBP-13": "low"}
    unmatched = flags[flags["type"] == "UNMATCHED_PAYMENT"]
    assert unmatched["id"].tolist() == ["UNMATCHED_PAYMENT-T_DPBC2ZTDETKJLT-20270213"]


def test_documents(flags):
    documents = flags[flags["type"] == "DOCUMENT_ISSUE"]
    assert set(documents["driver_code"].dropna()) == {"LBP-19"}
    assert set(documents["vehicle_code"].dropna()) == {"V-15"}


@pytest.mark.parametrize("days_left, expected", [(30, 1), (31, 0)])
def test_insurance_warning(days_left, expected, vehicles, drivers, config):
    expiry = config["report_cutoff"].date() + timedelta(days=days_left)
    vehicle = vehicles.head(1).assign(insurance_valid_until=expiry)
    nothing = pd.DataFrame(columns=["comment"])
    flags = document_flags(vehicle, drivers.head(0), nothing, config)
    assert len(flags) == expected


def test_claim_found_in_wave_is_not_flagged():
    claims = pd.DataFrame(
        [{"driver_code": "LBP-01", "claimed_date": date(2027, 2, 3), "amount": 11000}]
    )
    ledger = pd.DataFrame(
        [{"driver_code": "LBP-01", "timestamp": pd.Timestamp("2027-02-03 18:00"), "amount": 11000}]
    )
    assert claim_flags(claims, ledger) == []


def test_unpaid_driving_runs():
    days = [date(2027, 2, day) for day in (1, 2, 3, 4, 5)]
    runs = unpaid_driving_runs(days, driven=set(days), paid={days[2]})
    assert runs == [days[:2], days[3:]]


def test_flag_ids_are_unique(flags):
    doubled = flags.to_dict("records") * 2
    with pytest.raises(ValueError, match="Duplicate flag IDs"):
        build_flag_table(doubled)


def test_resolved_flag_is_closed(flags):
    resolutions = pd.DataFrame({"flag_id": [flags["id"][0]], "resolution": ["fait"]})
    remaining = open_flags(flags, resolutions)
    assert len(remaining) == len(flags) - 1
    assert flags["id"][0] not in set(remaining["id"])
