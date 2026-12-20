# CLAUDE.md

You are helping me build a take-home assessment for an "AI & Automation Specialist" role at a ride-hailing fleet in Abidjan, Côte d'Ivoire (currency XOF, team works in French).

## Business

The company gives each driver a car. Drivers work on Yango and pay a fixed daily amount (versement) Monday–Saturday. Part of it goes towards owning the car.

## Dataset

Folder: `fleet_dataset/` (period 1–21 Feb 2027, report time Mon 22 Feb 2027 08:00):

- `drivers.csv`
- `vehicles.csv`
- `vehicle_assignments.csv`
- `wave_business_transactions.csv`
- `whatsapp_ops_group_export.txt`
- `downtime_log.csv`
- `yango_daily_earnings.csv`
- `README.md`

`fleet_dataset/README.md` contains the official fleet rules and the balance definition. They are the source of truth.

## Balance

Balance = opening balance + amounts due 1–21 Feb − payments received up to 22 Feb 08:00.

- Positive = driver owes.
- Days behind = balance / daily rate.

The graders have an answer key for every driver's balance. Accuracy is the top priority.

## Stack

Python 3.11+, pandas, pytest. Ops interface: Streamlit (Step 12), deployed to Streamlit Community Cloud (Step 12b) so the reviewer and ops team only open a link.

Therefore:

- Relative paths only.
- All dependencies in `requirements.txt`.
- No secrets in code.
- The engine must run without any API key (LLM output is saved to files and committed).

## Engineering rules (follow strictly)

- Simple beats complex. No over-engineering, no extra abstractions.
- One way to do each thing. No fallbacks, no "try A then B".
- Fail fast: raise clear errors when inputs break preconditions.
- One function = one responsibility.
- Never invent columns, files or values. Read the actual files before writing code.
- Every decision on an unclear data case goes into `ASSUMPTIONS.md` (format: ID, case, evidence from data, decision, impact on balance).
- Do only the current step. Do not build later steps.

## End of each step

List files changed, show how to run it, list new assumptions, list open questions. Then stop.
