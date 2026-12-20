"""Run every step in order. Command line: python -m fleet.pipeline"""

from pathlib import Path

import pandas as pd

from fleet.config import load_config
from fleet.downtime import build_waivers, resolve_downtime
from fleet.flags import (
    assumption_flags,
    build_flag_table,
    claim_flags,
    conflict_flags,
    debt_flags,
    document_flags,
    driving_without_paying_flags,
    open_flags,
    partial_payment_flags,
    unmatched_flags,
    unverified_downtime_flags,
)
from fleet.ledger import build_balances, build_ledger, build_statement, check_reconciliation
from fleet.load import (
    load_assignments,
    load_downtime_decisions,
    load_downtime_log,
    load_driver_absences,
    load_drivers,
    load_flag_resolutions,
    load_low_confidence_assumptions,
    load_payer_aliases,
    load_trips,
    load_vehicles,
    load_wave,
    load_wave_corrections,
)
from fleet.obligations import build_obligations
from fleet.reminders import build_reminders
from fleet.summary import build_summary, render_summary
from fleet.wave import (
    PAYMENT_COLUMNS,
    UNMATCHED_COLUMNS,
    apply_corrections,
    classify_wave,
    unmatched_payments,
)
from fleet.whatsapp import cash_events, payment_claims, read_messages

PROJECT_DIR = Path(__file__).parents[2]
INPUT_DIR = PROJECT_DIR / "data" / "input"
MANUAL_DIR = PROJECT_DIR / "data" / "manual"
OUTPUT_DIR = PROJECT_DIR / "data" / "output"
TEMPLATES_DIR = PROJECT_DIR / "templates" / "fr"


def compute(input_dir: Path, manual_dir: Path, config: dict) -> dict:
    """Return the results of every step, without writing anything."""
    drivers = load_drivers(input_dir, config)
    vehicles = load_vehicles(input_dir, config)
    assignments = load_assignments(input_dir)

    classified = classify_wave(
        load_wave(input_dir, config), drivers, load_payer_aliases(manual_dir, drivers), config
    )
    wave_payments = apply_corrections(classified, load_wave_corrections(manual_dir, drivers))
    messages = read_messages(input_dir / "whatsapp_ops_group_export.txt")
    cash = cash_events(messages, drivers, config)

    downtime = resolve_downtime(
        load_downtime_log(input_dir, vehicles), load_downtime_decisions(manual_dir), config
    )
    trips = load_trips(input_dir, vehicles)
    waivers = build_waivers(
        downtime,
        load_driver_absences(manual_dir, drivers),
        assignments,
        trips,
        config,
    )
    obligations = build_obligations(drivers, vehicles, assignments, waivers, config)

    ledger = build_ledger(wave_payments, cash)
    balances, unpaid = build_balances(
        drivers, vehicles, assignments, obligations, ledger, config
    )
    statement = build_statement(drivers, obligations, ledger, config)
    check_reconciliation(wave_payments, cash, balances, unpaid, statement)

    unmatched = unmatched_payments(wave_payments)
    claims = payment_claims(messages, drivers, config)
    flags = build_flag_table(
        debt_flags(balances, config)
        + partial_payment_flags(ledger, obligations, balances, config)
        + unmatched_flags(unmatched, cash)
        + conflict_flags(wave_payments)
        + claim_flags(claims, ledger, drivers)
        + unverified_downtime_flags(waivers, trips)
        + driving_without_paying_flags(obligations, ledger, balances, trips, config)
        + document_flags(vehicles, drivers, downtime, config)
        + assumption_flags(load_low_confidence_assumptions(manual_dir))
    )

    flags = open_flags(flags, load_flag_resolutions(manual_dir))
    summary = build_summary(wave_payments, cash, balances, waivers, flags, trips, config)
    reminders = build_reminders(balances, drivers, flags, TEMPLATES_DIR, config)

    return {
        "payments_wave": wave_payments[PAYMENT_COLUMNS],
        "unmatched_wave": unmatched[UNMATCHED_COLUMNS],
        "cash_events": cash,
        "waivers": waivers,
        "obligations": obligations,
        "ledger": ledger,
        "balances": balances,
        "unpaid_days": unpaid,
        "statement": statement,
        "flags": flags,
        "reminders": reminders,
        "summary": summary,
    }


def write_outputs(results: dict, output_dir: Path) -> None:
    """Write each table to CSV and the summary to Markdown. Daily documents carry their date."""
    output_dir.mkdir(exist_ok=True)
    summary = results["summary"]
    report_date = summary["report_date"]
    for name, table in results.items():
        if isinstance(table, pd.DataFrame):
            file_name = f"{name}_{report_date}" if name == "reminders" else name
            table.to_csv(output_dir / f"{file_name}.csv", index=False)
    (output_dir / f"summary_{report_date}.md").write_text(
        render_summary(summary), encoding="utf-8", newline="\n"
    )


def run() -> dict:
    """Compute everything from the repository files and write data/output."""
    results = compute(INPUT_DIR, MANUAL_DIR, load_config(PROJECT_DIR / "config.yaml"))
    write_outputs(results, OUTPUT_DIR)
    return results


if __name__ == "__main__":
    balances = run()["balances"]
    print(balances.to_string(index=False))
    print(f"Total owed: {balances['balance'].clip(lower=0).sum()} XOF")
