# Independent verification of the balances

## Method

[scripts/verify_balances.py](../scripts/verify_balances.py) recomputes every balance without the engine:

- It imports nothing from `src/fleet` and uses only the Python standard library.
- It reads the raw files in `data/input/`, not the files in `data/manual/`.
- The decisions on unclear cases were copied by hand from [ASSUMPTIONS.md](../ASSUMPTIONS.md). The cash amounts were read by a person from the WhatsApp export, line by line.
- Where possible it takes another route than the engine:

| Figure | Engine | Verification |
| --- | --- | --- |
| Driver of a Wave payment | Code in the message, then phone, then alias | Phone only, then the list of third parties |
| Cash | Parses the messages | Amounts typed by hand, checked against the line |
| Days due | Contract dates and daily table | Assignment dates and weekday count |
| Oldest unpaid day | Pays each debt in turn | First day when the cumulated debt exceeds the payments |

Six figures are compared per driver: opening balance, amount due, received, balance, days behind, oldest unpaid day.

Run it with `python scripts/verify_balances.py`. The test suite runs it too.

## Result: 22 drivers, 0 differences

| Driver | Opening | Due | Received | Balance | Days behind | Oldest unpaid | Engine |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| LBP-01 | 0 | 198000 | 198000 | 0 | 0.0 | - | same |
| LBP-02 | 11000 | 198000 | 196000 | 13000 | 1.2 | 2027-02-19 | same |
| LBP-03 | 0 | 198000 | 198000 | 0 | 0.0 | - | same |
| LBP-04 | 0 | 198000 | 198000 | 0 | 0.0 | - | same |
| LBP-05 | 6000 | 198000 | 136000 | 68000 | 6.2 | 2027-02-13 | same |
| LBP-06 | 0 | 198000 | 198000 | 0 | 0.0 | - | same |
| LBP-07 | -12000 | 252000 | 270000 | -30000 | 0.0 | - | same |
| LBP-08 | 0 | 165000 | 165000 | 0 | 0.0 | - | same |
| LBP-09 | 44000 | 99000 | 58000 | 85000 | 7.7 | 2027-02-02 | same |
| LBP-10 | 0 | 198000 | 196000 | 2000 | 0.2 | 2027-02-20 | same |
| LBP-11 | 0 | 198000 | 132000 | 66000 | 6.0 | 2027-02-15 | same |
| LBP-12 | 0 | 252000 | 252000 | 0 | 0.0 | - | same |
| LBP-13 | 0 | 198000 | 198000 | 0 | 0.0 | - | same |
| LBP-14 | 0 | 198000 | 165000 | 33000 | 3.0 | 2027-02-18 | same |
| LBP-15 | 0 | 176000 | 176000 | 0 | 0.0 | - | same |
| LBP-16 | 33000 | 198000 | 213000 | 18000 | 1.6 | 2027-02-19 | same |
| LBP-17 | -11000 | 198000 | 187000 | 0 | 0.0 | - | same |
| LBP-18 | 0 | 198000 | 165000 | 33000 | 3.0 | 2027-02-18 | same |
| LBP-19 | 0 | 198000 | 198000 | 0 | 0.0 | - | same |
| LBP-20 | 14000 | 252000 | 266000 | 0 | 0.0 | - | same |
| LBP-21 | 0 | 88000 | 85000 | 3000 | 0.3 | 2027-02-20 | same |
| LBP-22 | 0 | 132000 | 132000 | 0 | 0.0 | - | same |

Total owed: **321 000 XOF** by 9 drivers.

## Differences and fixes

The first comparison already matched, so the engine needed no correction in this step.

Because a check that always agrees proves nothing, three errors were planted on purpose. Each one was detected:

| Planted error | Detected on |
| --- | --- |
| LBP-05's balance changed to 57 000 in `balances.csv` | LBP-05 |
| One waived day removed for LBP-15 | LBP-15 |
| Duplicate transaction counted twice | LBP-12 |

## Every Wave franc is accounted for

| Merchant payments in the export | XOF |
| --- | ---: |
| Credited to drivers (daily payments, before the refund) | 3 833 000 |
| Security deposits (A-07) | 200 000 |
| Duplicate export row (A-01) | 14 000 |
| Unidentified payment (A-06) | 11 000 |
| **Total of the 324 merchant payment rows** | **4 058 000** |

Credited to drivers in the end: 3 833 000 − 14 000 refund + 163 000 cash = **3 982 000**.

## Assumptions checked against the rules

| Rule | Assumptions that depend on it | Consistent |
| --- | --- | --- |
| 1. Monday to Saturday | A-13, A-19 | Yes |
| 2. Rate by category | None. `vehicles.csv` agrees with the rule for all 21 vehicles | Yes |
| 3. Wave with code, or cash | A-03, A-06, A-09 | Yes. The rule does not say what to do with a wrong code |
| 4. Full amount credited | A-02, A-04, A-05, A-22 | Yes |
| 5. Deposit apart | A-07 | Yes |
| 6. Waived days | A-08, A-10, A-11, A-12, A-14, A-15, A-17, A-23 | Yes |
| 7. Oldest first | None. Affects the age of the debt, not the balance | Yes |
| 8. Leaving drivers | A-18 | Yes |
| 9. Opening balance | None | Yes |
| Balance definition | A-01, A-16, A-21 | Yes |

## What this does not prove

Both computations share the same reading of the unclear cases. If a decision in ASSUMPTIONS.md is wrong, both are wrong together. Two decisions need a person: A-06 (Tanoh Emmanuel's payment) and A-16 (LBP-05's announced payment). Each can move one balance by 11 000.
