Live app: https://lbp-flotte-w53ej4nstrw2957gup3elv.streamlit.app · in English: https://lbp-flotte-w53ej4nstrw2957gup3elv.streamlit.app/?language=English (deployment notes: [docs/deploy.md](docs/deploy.md))

# LBP fleet payments

This tool tells the operations team of a ride-hailing fleet in Abidjan, every morning:

- what each driver owes and since when;
- which payments and claims need checking;
- which reminder to send to whom, already written in French, with an English translation.

It covers 1–21 February 2027, as of Monday 22 February 2027 08:00 (Abidjan time). The data is synthetic.

**Result:** 9 of 22 drivers owe a total of **321 000 XOF**. All balances are in [docs/results.md](docs/results.md), and an independent script confirms each one ([docs/verification.md](docs/verification.md)).

**Limitation of the hosted app:** approvals and uploads are reset when the app restarts. The reference results come from the files in this repository.

## Run it locally

Needs Python 3.11 or later. No API key is needed.

```
pip install -r requirements.txt
streamlit run app.py
```

| Task | Command |
| --- | --- |
| Recompute everything in `data/output/` | `python -m fleet.pipeline` |
| Run the tests | `python -m pytest` |
| Check the balances without the engine | `python scripts/verify_balances.py` |

## How it works

```mermaid
flowchart LR
  I[data/input<br/>raw exports] --> E[Engine]
  M[data/manual<br/>decisions by people] --> E
  C[config.yaml<br/>rules] --> E
  E --> O[data/output<br/>balances, flags, summary, reminders]
  E --> A[app.py]
  A -->|new decisions| M
```

Every amount comes from tested Python rules. No AI model is called ([docs/ai_usage.md](docs/ai_usage.md)). A payment that no rule can match is never guessed: it is listed for a person to assign.

## Folders

| Path | Content |
| --- | --- |
| `app.py` | The app for the ops team, in French and English |
| `config.yaml` | All business rules that can change |
| `src/fleet/` | The engine. Start with `pipeline.py`, which runs every step in order |
| `templates/fr/`, `templates/en/` | Texts of the reminders sent to drivers, and their English translation |
| `data/input/` | The original dataset. Never edit it |
| `data/manual/` | Decisions by people: payer aliases, corrections, downtime, resolved flags |
| `data/output/` | Results, regenerated at each run |
| `scripts/` | Independent verification |
| `tests/` | Tests |
| `fleet_dataset/` | The dataset as received, identical to `data/input/` |

## Documents

| Document | For |
| --- | --- |
| [ASSUMPTIONS.md](ASSUMPTIONS.md) | Every decision on an unclear case, with evidence and impact |
| [docs/results.md](docs/results.md) | Final balances and the summary of 22 February |
| [docs/part_a.md](docs/part_a.md) | Data, payment recommendation, target system, first 4 weeks |
| [docs/guide_ops_fr.md](docs/guide_ops_fr.md) | Guide for the ops team, in French |
| [docs/guide_ops_en.md](docs/guide_ops_en.md) | The same guide in English |
| [docs/verification.md](docs/verification.md) | Independent check of the balances |
| [docs/waivers.md](docs/waivers.md) | Why each downtime day is waived or not |
| [docs/live_data.md](docs/live_data.md) | Moving from files to Wave and Yango APIs |
| [docs/ai_usage.md](docs/ai_usage.md) | Where AI was used, and where not |
| [docs/data_profile.md](docs/data_profile.md) | What is in the raw files |
| [docs/deploy.md](docs/deploy.md) | Deploying the app |
| [docs/demo_script.md](docs/demo_script.md) | Script of the 4-minute demo |
| [docs/live_change_practice.md](docs/live_change_practice.md) | Likely rule changes and how to make them |

## Change a rule

Edit `config.yaml`, then run `python -m fleet.pipeline`. The run stops with a clear message if a key is missing.

Example: to make 10 February a holiday, write

```yaml
non_payable_dates: [2027-02-10]
```

## How the fleet rules map to `config.yaml`

The rules are in [data/input/README.md](data/input/README.md).

| Rule | Config key | To change it |
| --- | --- | --- |
| 1. Payment due Monday to Saturday | `payable_weekdays`, `non_payable_dates` | Add a holiday: `non_payable_dates: [2027-02-10]` |
| 2. Daily amount per category | `daily_rate`, `currency` | Edit the amount |
| 3. Wave with driver code, or cash | `payments.driver_code_regex`, `payments.wave_credited_types`, `payments.wave_excluded_types`, `whatsapp` | Edit the accepted code format or transaction types |
| 4. Full amount credited, fees on the company | `payments.wave_credited_column` | `amount` is gross, `net_amount` is after fees |
| 5. Deposit kept apart | `deposit.amount`, `deposit.keyword` | Edit the amount or the word that identifies a deposit |
| 6. Waived days | `downtime.waivable_reasons`, `downtime.non_waivable_reasons`, `downtime.waive_partial_days` | Move a reason from one list to the other |
| 7. Oldest unpaid amount first | `payments.allocation_order` | Only `oldest_first` is supported. Another order needs code |
| 8. Nothing due after the last working day | None | The date is data: `contract_end` in `drivers.csv` |
| 9. Opening balance | `opening_balance_column` | Point to the new column each month |
| Flags and reminders | `flags`, `reminders` | Edit the thresholds in days |
| Balance definition | `period_start`, `period_end`, `report_cutoff`, `timezone` | Edit the dates |

The balance formula itself and the meaning of rule 8 are fixed in code, because they define what a balance is.
