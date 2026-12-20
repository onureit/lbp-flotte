"""Recompute every balance without the engine and compare with data/output/balances.csv.

Uses only the standard library and the raw files. The decisions on unclear cases are written
below by hand from ASSUMPTIONS.md, so a mistake in the engine or in data/manual shows up here.
Run: python scripts/verify_balances.py
"""

import csv
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).parents[1]
INPUT = ROOT / "data" / "input"

# Phone (last 10 digits) of people who are not in drivers.csv: A-04, A-05.
THIRD_PARTIES = {"0714248945": "LBP-04", "0566262717": "LBP-19"}
# A-03: the code typed belongs to another driver.
TYPED_WRONG_CODE = {"T_CRE6V6FWZLUZ6W": "LBP-13"}
# A-06: nobody is credited.
UNALLOCATED = {"T_DPBC2ZTDETKJLT"}
# A-07: security deposits, rule 5.
DEPOSITS = {"T_S1SIZZFF80T34O", "T_4A1WD3J54OLAFW", "T_TLBJDQ1LU1VESJ"}
# A-11, A-12: full days outside the driver's control, rule 6.
WAIVED = {
    "LBP-15": {date(2027, 2, 3), date(2027, 2, 4)},
    "LBP-08": {date(2027, 2, 9), date(2027, 2, 10), date(2027, 2, 11)},
}
# A-09: line of the WhatsApp export, amount read by a person, text that must be on that line.
CASH_LBP_02 = [
    (3, 22000, "22 000"),
    (6, 22000, "22k"),
    (8, 22000, "22 000"),
    (12, 20000, "20 000, pas 22 000"),  # replaces line 11
    (16, 22000, "22 000"),
    (17, 11000, "11 000"),
    (21, 22000, "22 000"),
    (25, 11000, "11 000"),
    (26, 11000, "11 000"),
]
RATES = {"Economy": 11000, "Comfort": 14000}  # rule 2
PERIOD_START, PERIOD_END = date(2027, 2, 1), date(2027, 2, 21)
CUTOFF = "2027-02-22T08:00:00Z"


def read(name: str) -> list[dict]:
    with (INPUT / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def last_ten_digits(phone: str) -> str:
    return "".join(char for char in phone if char.isdigit())[-10:]


def payer_of(row: dict, driver_of_phone: dict[str, str]) -> str:
    """Identify the driver from the payer's phone only. The codes are checked separately."""
    if row["transaction_id"] in TYPED_WRONG_CODE:
        return TYPED_WRONG_CODE[row["transaction_id"]]
    phone = last_ten_digits(row["counterparty_mobile"])
    return driver_of_phone.get(phone) or THIRD_PARTIES[phone]


def wave_received(driver_of_phone: dict[str, str]) -> dict[str, int]:
    """Add up the gross Wave amounts per driver, each transaction once (A-01, rule 4)."""
    received, seen = {}, set()
    for row in read("wave_business_transactions.csv"):
        txn = row["transaction_id"]
        if txn in seen or row["type"] not in ("merchant_payment", "refund"):
            continue
        seen.add(txn)
        if txn in DEPOSITS | UNALLOCATED or row["timestamp"] > CUTOFF:
            continue
        driver = payer_of(row, driver_of_phone)
        received[driver] = received.get(driver, 0) + int(row["amount"])
    return received


def cash_received() -> int:
    lines = (INPUT / "whatsapp_ops_group_export.txt").read_text(encoding="utf-8").splitlines()
    for number, _, text in CASH_LBP_02:
        line = lines[number - 1]
        assert "Caisse Bureau" in line and "Bamba" in line and text in line, line
    return sum(amount for _, amount, _ in CASH_LBP_02)


def due_dates(assignment: dict, waived: set[date]) -> list[date]:
    """List Monday to Saturday within the assignment (rules 1 and 8), without waived days."""
    first = max(PERIOD_START, date.fromisoformat(assignment["assigned_from"]))
    last = PERIOD_END
    if assignment["assigned_to"]:
        last = min(last, date.fromisoformat(assignment["assigned_to"]))
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    return [day for day in days if day.isoweekday() <= 6 and day not in waived]


def oldest_unpaid(opening: int, dates: list[date], rate: int, received: int) -> str:
    """Return the first day whose cumulated debt is above what was received (rule 7)."""
    owed = opening
    if owed > received and opening > 0:
        return "2027-01-31"
    for day in dates:
        owed += rate
        if owed > received:
            return day.isoformat()
    return ""


def recompute() -> dict[str, tuple]:
    drivers = read("drivers.csv")
    category = {row["vehicle_code"]: row["category"] for row in read("vehicles.csv")}
    assignment_of = {row["driver_code"]: row for row in read("vehicle_assignments.csv")}
    driver_of_phone = {
        last_ten_digits(row[column]): row["driver_code"]
        for row in drivers
        for column in ("phone", "phone_2")
        if row[column]
    }
    wave, cash = wave_received(driver_of_phone), cash_received()
    results = {}
    for row in drivers:
        code = row["driver_code"]
        opening = int(row["opening_balance_xof_2027_01_31"])
        assignment = assignment_of[code]
        rate = RATES[category[assignment["vehicle_code"]]]
        dates = due_dates(assignment, WAIVED.get(code, set()))
        due = rate * len(dates)
        received = wave[code] + (cash if code == "LBP-02" else 0)
        balance = opening + due - received
        results[code] = (
            opening,
            due,
            received,
            balance,
            round(max(balance, 0) / rate, 1),
            oldest_unpaid(opening, dates, rate, received),
        )
    return results


def engine_results() -> dict[str, tuple]:
    with (ROOT / "data" / "output" / "balances.csv").open(encoding="utf-8", newline="") as file:
        return {
            row["driver_code"]: (
                int(row["opening"]),
                int(row["due_period"]),
                int(row["received"]),
                int(row["balance"]),
                float(row["days_behind"]),
                row["oldest_unpaid_date"],
            )
            for row in csv.DictReader(file)
        }


def main() -> int:
    """Print one Markdown line per driver. Return the number of differences."""
    ours, engine = recompute(), engine_results()
    print("| Driver | Opening | Due | Received | Balance | Days behind | Oldest unpaid | Engine |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |")
    differences = 0
    for code in sorted(ours.keys() | engine.keys()):
        same = ours.get(code) == engine.get(code)
        differences += not same
        cells = " | ".join(str(value) for value in ours[code][:5])
        verdict = "same" if same else f"DIFFERENT: {engine.get(code)}"
        print(f"| {code} | {cells} | {ours[code][5] or '-'} | {verdict} |")
    owed = sum(max(row[3], 0) for row in ours.values())
    print(f"\n{len(ours)} drivers, {differences} differences, total owed {owed} XOF")
    return differences


if __name__ == "__main__":
    raise SystemExit(main())
