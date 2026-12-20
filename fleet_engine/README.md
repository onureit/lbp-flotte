# Fleet engine

Computes what each driver owes for 1–21 February 2027, as of Monday 22 February 2027 08:00 (Abidjan time).

Status: business rules, and loading of drivers, vehicles and assignments. Payments and balances are not computed yet.

## Run

Needs Python 3.11 or later. From this folder:

```
pip install -r requirements.txt
python -m pytest
```

## Layout

| Path | Content |
| --- | --- |
| `config.yaml` | All business rules that can change |
| `src/fleet/` | The engine |
| `data/input/` | The original dataset. Never edit it |
| `data/manual/` | Files maintained by people: resolutions, approved cash payments |
| `data/output/` | Generated results |
| `tests/` | Tests |
| `ASSUMPTIONS.md` | Decision taken for each unclear data case |

## How the fleet rules map to `config.yaml`

The rules are in [data/input/README.md](data/input/README.md).

| Rule | Config key | To change it |
| --- | --- | --- |
| 1. Payment due Monday to Saturday | `payable_weekdays`, `non_payable_dates` | Add a holiday: `non_payable_dates: [2027-02-10]` |
| 2. Daily amount per category | `daily_rate`, `currency` | Edit the amount |
| 3. Wave with driver code, or cash | `payments.driver_code_regex`, `payments.wave_credited_types` | Edit the accepted code format or transaction types |
| 4. Full amount credited, fees on the company | `payments.wave_credited_column` | `amount` is gross, `net_amount` is after fees |
| 5. Deposit kept apart | `deposit.amount`, `deposit.keyword` | Edit the amount or the word that identifies a deposit |
| 6. Waived days | `downtime.waivable_reasons`, `downtime.non_waivable_reasons`, `downtime.waive_partial_days` | Move a reason from one list to the other |
| 7. Oldest unpaid amount first | `payments.allocation_order` | Only `oldest_first` is planned. Another order needs code |
| 8. Nothing due after the last working day | None | The date is data: `contract_end` in `drivers.csv` |
| 9. Opening balance | `opening_balance_column` | Point to the new column each month |
| Balance definition | `period_start`, `period_end`, `report_cutoff`, `timezone` | Edit the dates |

The balance formula itself and the meaning of rule 8 are fixed in code, because they define what a balance is.
