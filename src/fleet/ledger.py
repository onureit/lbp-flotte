"""Combine opening balances, amounts due and payments into balances."""

from datetime import date, timedelta

import pandas as pd

from fleet.normalize import active_days, daily_rate_for, days_between, driver_vehicle_on

LEDGER_COLUMNS = ["ref", "timestamp", "driver_code", "source", "kind", "amount"]
BALANCE_COLUMNS = [
    "driver_code",
    "name",
    "vehicle",
    "opening",
    "due_period",
    "received",
    "balance",
    "days_behind",
    "oldest_unpaid_date",
    "status",
]
UNPAID_COLUMNS = ["driver_code", "date", "amount_unpaid"]
STATEMENT_COLUMNS = ["driver_code", "date", "due", "reason_zero", "wave", "cash", "balance"]


def build_ledger(wave_payments: pd.DataFrame, cash: pd.DataFrame) -> pd.DataFrame:
    """Return every amount credited to a driver. Refunds are negative, deposits are left out."""
    is_counted = wave_payments["kind"].isin(["daily", "refund"])
    wave = wave_payments[is_counted & wave_payments["driver_code"].notna()]
    wave = wave.rename(columns={"txn_id": "ref"}).assign(source="wave")
    approved = cash[cash["status"] == "approved"]
    approved = approved.rename(columns={"event_id": "ref"}).assign(source="cash", kind="daily")
    ledger = pd.concat([wave[LEDGER_COLUMNS], approved[LEDGER_COLUMNS]])
    return ledger.astype({"amount": int}).sort_values(["timestamp", "ref"], ignore_index=True)


def allocate_oldest_first(
    debts: list[tuple[date, int]], received: int
) -> list[tuple[date, int]]:
    """Pay the debts in order with the total received. Return the (date, rest) still unpaid.

    The order of the payments does not matter: each one settles the oldest debt left,
    so what remains at the report time depends only on the total.
    """
    unpaid = []
    for day, amount in debts:
        paid = min(amount, max(received, 0))
        received -= paid
        if amount > paid:
            unpaid.append((day, amount - paid))
    return unpaid


def unpaid_days(
    opening: int, dues: list[tuple[date, int]], received: int, config: dict
) -> list[tuple[date, int]]:
    """Return the days still unpaid (rule 7). An opening debt is dated the day before the period."""
    if config["payments"]["allocation_order"] != "oldest_first":
        raise ValueError("Only the allocation order oldest_first is supported")
    opening_date = config["period_start"] - timedelta(days=1)
    opening_debt = [(opening_date, opening)] if opening > 0 else []
    opening_credit = max(-opening, 0)
    return allocate_oldest_first(opening_debt + dues, received + opening_credit)


def build_balances(
    drivers: pd.DataFrame,
    vehicles: pd.DataFrame,
    assignments: pd.DataFrame,
    obligations: pd.DataFrame,
    ledger: pd.DataFrame,
    config: dict,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (balances, unpaid days). Balance = opening + due - received."""
    balances, unpaid_rows = [], []
    for driver in drivers.itertuples():
        code, opening = driver.driver_code, driver.opening_balance
        owed = obligations[(obligations["driver_code"] == code) & (obligations["amount_due"] > 0)]
        due = int(owed["amount_due"].sum())
        received = int(ledger.loc[ledger["driver_code"] == code, "amount"].sum())
        balance = opening + due - received

        unpaid = unpaid_days(opening, list(zip(owed["date"], owed["amount_due"])), received, config)
        unpaid_rows += [(code, day, amount) for day, amount in unpaid]

        last_day = active_days(code, drivers, config)[-1]
        rate = daily_rate_for(code, last_day, assignments, vehicles, config)
        balances.append(
            (
                code,
                driver.full_name,
                driver_vehicle_on(code, last_day, assignments),
                opening,
                due,
                received,
                balance,
                round(max(balance, 0) / rate, 1),
                unpaid[0][0] if unpaid else None,
                driver.status,
            )
        )
    return (
        pd.DataFrame(balances, columns=BALANCE_COLUMNS),
        pd.DataFrame(unpaid_rows, columns=UNPAID_COLUMNS),
    )


def build_statement(
    drivers: pd.DataFrame, obligations: pd.DataFrame, ledger: pd.DataFrame, config: dict
) -> pd.DataFrame:
    """Return the day-by-day account of each driver, up to the day of the report."""
    due = obligations.set_index(["driver_code", "date"])
    paid = ledger.groupby(["driver_code", ledger["timestamp"].dt.date, "source"])["amount"].sum()
    rows = []
    for driver in drivers.itertuples():
        balance = driver.opening_balance
        for day in days_between(config["period_start"], config["report_cutoff"].date()):
            key = (driver.driver_code, day)
            amount, reason = (
                due.loc[key, ["amount_due", "reason_zero"]]
                if day <= config["period_end"]
                else (0, "after_period")
            )
            wave, cash = (int(paid.get((*key, source), 0)) for source in ("wave", "cash"))
            balance += amount - wave - cash
            rows.append((*key, amount, reason, wave, cash, balance))
    return pd.DataFrame(rows, columns=STATEMENT_COLUMNS)


def check_reconciliation(
    wave_payments: pd.DataFrame,
    cash: pd.DataFrame,
    balances: pd.DataFrame,
    unpaid: pd.DataFrame,
    statement: pd.DataFrame,
) -> None:
    """Fail if the balances do not add up to the payments and to the other views."""
    matched = wave_payments[wave_payments["driver_code"].notna()]
    daily = matched.loc[matched["kind"] == "daily", "amount"].sum()
    refunds = -matched.loc[matched["kind"] == "refund", "amount"].sum()
    approved = cash.loc[cash["status"] == "approved", "amount"].sum()
    received = balances["received"].sum()
    if daily + approved - refunds != received:
        raise ValueError(f"Received {received} but payments are {daily + approved - refunds}")
    if unpaid["amount_unpaid"].sum() != balances["balance"].clip(lower=0).sum():
        raise ValueError("The unpaid days do not add up to the debts")
    closing = statement.groupby("driver_code")["balance"].last()
    if not closing.equals(balances.set_index("driver_code")["balance"]):
        raise ValueError("The day-by-day accounts do not end at the balances")
