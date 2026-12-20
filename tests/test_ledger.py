from datetime import date

import pandas as pd
import pytest

from fleet.ledger import allocate_oldest_first, check_reconciliation, unpaid_days
from fleet.pipeline import compute


@pytest.fixture(scope="module")
def results(input_dir, config):
    return compute(input_dir, input_dir.parent / "manual", config)


# opening, due and received are worked out by hand from the rules and the raw files.
@pytest.mark.parametrize(
    "driver_code, opening, due, received, balance, days_behind, oldest",
    [
        ("LBP-02", 11000, 18 * 11000, 163000 + 33000, 13000, 1.2, date(2027, 2, 19)),
        ("LBP-04", 0, 18 * 11000, 7 * 11000 + 11 * 11000, 0, 0, None),
        ("LBP-05", 6000, 18 * 11000, 17 * 8000, 68000, 6.2, date(2027, 2, 13)),
        ("LBP-07", -12000, 18 * 14000, 18 * 15000, -30000, 0, None),
        ("LBP-08", 0, 15 * 11000, 15 * 11000, 0, 0, None),
        ("LBP-09", 44000, 9 * 11000, 33000 + 5000 + 20000, 85000, 7.7, date(2027, 2, 2)),
        ("LBP-12", 0, 18 * 14000, 19 * 14000 - 14000, 0, 0, None),
        ("LBP-15", 0, 16 * 11000, 16 * 11000, 0, 0, None),
        ("LBP-16", 33000, 18 * 11000, 15 * 11000 + 3 * 16000, 18000, 1.6, date(2027, 2, 19)),
        ("LBP-17", -11000, 18 * 11000, 17 * 11000, 0, 0, None),
        ("LBP-18", 0, 18 * 11000, 15 * 11000, 33000, 3.0, date(2027, 2, 18)),
        ("LBP-21", 0, 8 * 11000, 7 * 11000 + 8000, 3000, 0.3, date(2027, 2, 20)),
        ("LBP-22", 0, 12 * 11000, 12 * 11000, 0, 0, None),
    ],
)
def test_balances(driver_code, opening, due, received, balance, days_behind, oldest, results):
    row = results["balances"].set_index("driver_code").loc[driver_code]
    assert (row.opening, row.due_period, row.received) == (opening, due, received)
    assert (row.balance, row.days_behind) == (balance, days_behind)
    assert row.oldest_unpaid_date == oldest or (oldest is None and pd.isna(row.oldest_unpaid_date))


def test_payments_after_leaving_still_reduce_the_debt(results):
    ledger = results["ledger"]
    late = ledger[(ledger["driver_code"] == "LBP-09") & (ledger["timestamp"] > "2027-02-11")]
    assert late["amount"].tolist() == [10000, 10000]


def test_statement_ends_at_the_balance(results):
    statement = results["statement"]
    last = statement[statement["date"] == date(2027, 2, 22)].set_index("driver_code")["balance"]
    assert last.equals(results["balances"].set_index("driver_code")["balance"])


def test_oldest_debt_is_paid_first():
    debts = [(date(2027, 1, 31), 5000), (date(2027, 2, 1), 11000), (date(2027, 2, 2), 11000)]
    assert allocate_oldest_first(debts, 12000) == [
        (date(2027, 2, 1), 4000),
        (date(2027, 2, 2), 11000),
    ]
    assert allocate_oldest_first(debts, 99000) == []


def test_opening_debt_and_credit(config):
    dues = [(date(2027, 2, 1), 11000)]
    assert unpaid_days(5000, dues, 0, config) == [(date(2027, 1, 31), 5000)] + dues
    assert unpaid_days(-11000, dues, 0, config) == []


def test_other_allocation_order_is_rejected(config):
    changed = config | {"payments": config["payments"] | {"allocation_order": "newest_first"}}
    with pytest.raises(ValueError, match="oldest_first"):
        unpaid_days(0, [], 0, changed)


def test_reconciliation_detects_a_lost_payment(results):
    balances = results["balances"].assign(received=results["balances"]["received"] - 1)
    with pytest.raises(ValueError, match="Received"):
        check_reconciliation(
            results["payments_wave"],
            results["cash_events"],
            balances,
            results["unpaid_days"],
            results["statement"],
        )
