# Practice for live changes

Six changes likely to be asked during a call. None is implemented. The starting point is 321 000 XOF owed by 9 drivers.

Routine for each: say the rule in one sentence, ask about the unclear part, write the test, change the code, run `python -m pytest`, run `python -m fleet.pipeline`, compare the total.

| # | Change | Files | Lines | New total owed |
| --- | --- | --- | --- | --- |
| 1 | Comfort rate becomes 15 000 | 2 data files | 4 | 357 000 |
| 2 | 10 February is a holiday | `config.yaml` | 1 | 242 000 |
| 3 | Late fee of 5 000 above 3 days behind | config + `ledger.py` | about 25 | 336 000 |
| 4 | Partial-day downtime counts for half | config + `downtime.py`, `obligations.py` | about 15 | 321 000 |
| 5 | Deposit pays the debt on exit | new input + `ledger.py` | about 30 | 236 000 if LBP-09's deposit is 100 000 |
| 6 | Orange Money as a new source | `load.py`, `ledger.py`, `pipeline.py` | about 50 | 321 000 without data |

Totals 1 and 2 were computed with the engine. The others were worked out by hand from the current balances.

`scripts/verify_balances.py` has its own copy of the rules. After a rule change it will differ from the engine, and `test_independent_verification_agrees` will fail. Update its constants too: that is its purpose.

## 1. New rate for a category

- **Ask:** from which date? A change from the start of the period is data only.
- **Change:** `daily_rate.Comfort: 15000` in `config.yaml`, and `daily_rate_xof` for V-07, V-12 and V-20 in `vehicles.csv`. The engine stops if the two disagree.
- **Test to add:** due for LBP-12 = 18 × 15 000. Update the existing expected values for Comfort.
- **Effect:** +18 000 for each Comfort driver. LBP-07: −30 000 → −12 000. LBP-12 and LBP-20: 0 → 18 000.
- **If it starts during the month:** replace the number with a list of dates and rates, and choose the rate in `daily_rate_for()` in `normalize.py`. That function already receives the day. About 15 lines.

## 2. Public holiday

- **Change:** `non_payable_dates: [2027-02-10]`.
- **Test:** exists already, `test_holiday_from_config`.
- **Effect:** 20 drivers owe one day less, 229 000 in all. LBP-08 does not change, because that day was already waived. LBP-21 had not started. The total owed falls by 79 000 only, because drivers who were up to date move into credit.

## 3. Late fee after N days

- **Ask:** once or every day? On the balance at which moment? Also for drivers who left?
- **Example used here:** 5 000 once, if days behind is above 3 at the report time, for everyone.
- **Change:** `late_fee: {above_days: 3, amount: 5000}` in `config.yaml` and in `REQUIRED_KEYS`. In `build_balances()`, add a `late_fee` column and include it in the balance. Include it in `check_reconciliation()`, in the last line of `build_statement()` and in the unpaid days.
- **Test to add:** LBP-05 pays the fee, LBP-14 at exactly 3.0 days does not.
- **Effect:** LBP-05 → 73 000, LBP-09 → 90 000, LBP-11 → 71 000. Total +15 000.

## 4. Partial-day downtime counts for half

- **Ask:** half for any partial day, or from a number of hours?
- **Change:** replace `waive_partial_days: false` with `partial_day_share: 0.5`. `decide_downtime_day()` returns the share waived (0, 0.5 or 1) instead of yes or no. `build_obligations()` multiplies the rate by what is left.
- **Test to add:** LBP-06 owes 5 500 on 3 February.
- **Effect:** LBP-06: 0 → −5 500. The total owed does not change. DT-01 is the only partial day.

## 5. Deposit pays the debt when a driver leaves

- **Ask:** automatic, or approved by a person? What happens to the rest of the deposit?
- **Missing data:** LBP-09 started in January, so the deposit is not in these files. The engine must not assume 100 000.
- **Change:** a file `data/manual/deposits.csv` (driver, amount, date) and its loader. For drivers with status `left`, add a ledger line of kind `deposit_offset`, equal to the smaller of the deposit and the debt. Include this kind in `check_reconciliation()`.
- **Test to add:** debt 85 000 and deposit 100 000 give balance 0 and 15 000 to return. An active driver is never offset.
- **Effect, if the deposit is confirmed at 100 000:** LBP-09: 85 000 → 0, with 15 000 to return. Total 321 000 → 236 000, with 8 drivers owing.

## 6. Orange Money as a new source

- **Ask:** can we see a real export? Do not guess the columns.
- **Change:** `load_orange_money()` in `load.py`, which returns the same columns as `load_wave()`. `classify_wave()` then works unchanged on it, because the matching rules are the same. Let `build_ledger()` receive both tables, with `source="orange_money"`. Add a column in `build_statement()` and in the app, and a line in the reconciliation.
- **Watch out:** refunds and fees may be written differently. `check_wave()` only knows the types in the config, and stops on any other.
- **Test to add:** one Orange payment credits the right driver, and the reconciliation includes it.
- **Effect:** none until there is data. Each payment lowers one driver's balance by its amount.
