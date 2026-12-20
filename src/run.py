"""Run the engine: read data/input and data/manual, write data/output."""

from pathlib import Path

from fleet.config import load_config
from fleet.downtime import WAIVER_COLUMNS, build_waivers, resolve_downtime
from fleet.load import (
    load_assignments,
    load_downtime_decisions,
    load_downtime_log,
    load_driver_absences,
    load_drivers,
    load_payer_aliases,
    load_trips,
    load_vehicles,
    load_wave,
    load_wave_corrections,
)
from fleet.obligations import build_obligations
from fleet.whatsapp import cash_events, read_messages
from fleet.wave import (
    PAYMENT_COLUMNS,
    UNMATCHED_COLUMNS,
    apply_corrections,
    classify_wave,
    unmatched_payments,
)

PROJECT_DIR = Path(__file__).parents[1]
INPUT_DIR = PROJECT_DIR / "data" / "input"
MANUAL_DIR = PROJECT_DIR / "data" / "manual"
OUTPUT_DIR = PROJECT_DIR / "data" / "output"


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    config = load_config(PROJECT_DIR / "config.yaml")
    drivers = load_drivers(INPUT_DIR, config)
    aliases = load_payer_aliases(MANUAL_DIR, drivers)
    corrections = load_wave_corrections(MANUAL_DIR, drivers)
    classified = classify_wave(load_wave(INPUT_DIR, config), drivers, aliases, config)
    payments = apply_corrections(classified, corrections)
    unmatched = unmatched_payments(payments)

    messages = read_messages(INPUT_DIR / "whatsapp_ops_group_export.txt")
    cash = cash_events(messages, drivers, config)
    vehicles = load_vehicles(INPUT_DIR, config)
    downtime = resolve_downtime(
        load_downtime_log(INPUT_DIR, vehicles), load_downtime_decisions(MANUAL_DIR), config
    )
    assignments = load_assignments(INPUT_DIR)
    waivers = build_waivers(
        downtime,
        load_driver_absences(MANUAL_DIR, drivers),
        assignments,
        load_trips(INPUT_DIR, vehicles),
        config,
    )

    obligations = build_obligations(drivers, vehicles, assignments, waivers, config)

    payments[PAYMENT_COLUMNS].to_csv(OUTPUT_DIR / "payments_wave.csv", index=False)
    unmatched[UNMATCHED_COLUMNS].to_csv(OUTPUT_DIR / "unmatched_wave.csv", index=False)
    cash.to_csv(OUTPUT_DIR / "cash_events.csv", index=False)
    waivers[WAIVER_COLUMNS].to_csv(OUTPUT_DIR / "waivers.csv", index=False)
    obligations.to_csv(OUTPUT_DIR / "obligations.csv", index=False)
    print(f"Wave: {len(payments)} rows, {len(unmatched)} unmatched")
    print(f"Downtime: {len(waivers)} driver-days, {waivers['waived'].sum()} waived")


if __name__ == "__main__":
    main()
