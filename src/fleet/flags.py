"""List the cases that need attention from the ops team."""

from datetime import date, timedelta

import pandas as pd

from fleet import english
from fleet.french import format_date, format_days, format_xof
from fleet.normalize import fold_text

FLAG_COLUMNS = [
    "id",
    "type",
    "severity",
    "driver_code",
    "vehicle_code",
    "date",
    "detail_fr",
    "detail_en",
    "evidence",
]
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def make_flag(
    flag_type: str,
    severity: str,
    subject: str,
    day: date,
    detail_fr: str,
    detail_en: str,
    evidence: str,
    driver_code: str | None = None,
    vehicle_code: str | None = None,
) -> dict:
    """Return one flag. The ID stays the same from one run to the next."""
    return {
        "id": f"{flag_type}-{subject}-{day:%Y%m%d}",
        "type": flag_type,
        "severity": severity,
        "driver_code": driver_code,
        "vehicle_code": vehicle_code,
        "date": day,
        "detail_fr": detail_fr,
        "detail_en": detail_en,
        "evidence": evidence,
    }


def debt_flags(balances: pd.DataFrame, config: dict) -> list[dict]:
    """OVERDUE for active drivers who owe, LEFT_WITH_DEBT for those who left."""
    rules, report_date = config["flags"], config["report_cutoff"].date()
    flags = []
    for row in balances[balances["balance"] > 0].itertuples():
        owed = f"{format_xof(row.balance)} F ({format_days(row.days_behind)} de versement)"
        owed_en = (
            f"{english.format_xof(row.balance)} F "
            f"({english.format_days(row.days_behind)} of payments)"
        )
        if row.status == "left":
            flag_type, severity = "LEFT_WITH_DEBT", "high"
            detail = f"{row.name} a quitté la flotte et doit encore {owed}."
            detail_en = f"{row.name} has left the fleet and still owes {owed_en}."
        else:
            flag_type = "OVERDUE"
            severity = "low"
            if row.days_behind >= rules["overdue_medium_days"]:
                severity = "medium"
            if row.days_behind >= rules["overdue_high_days"]:
                severity = "high"
            detail = f"{row.name} doit {owed}."
            detail_en = f"{row.name} owes {owed_en}."
        evidence = (
            f"balances: opening {row.opening} + due {row.due_period} - received {row.received}; "
            f"oldest unpaid day {row.oldest_unpaid_date}"
        )
        flags.append(
            make_flag(
                flag_type,
                severity,
                row.driver_code,
                report_date,
                detail,
                detail_en,
                evidence,
                row.driver_code,
                row.vehicle,
            )
        )
    return flags


def partial_payment_flags(
    ledger: pd.DataFrame, obligations: pd.DataFrame, balances: pd.DataFrame, config: dict
) -> list[dict]:
    """PARTIAL_PAYMENT: one flag per driver who paid less than the daily rate on a due day."""
    due = obligations.set_index(["driver_code", "date"])["amount_due"]
    vehicles = balances.set_index("driver_code")["vehicle"]
    paid = ledger[ledger["amount"] > 0]
    paid = paid.assign(date=paid["timestamp"].dt.date)
    per_day = paid.groupby(["driver_code", "date"])["amount"].sum()
    shortfall = (due - per_day).dropna()
    flags = []
    for code, missing in shortfall[shortfall > 0].groupby(level="driver_code"):
        count, last_day = len(missing), missing.index[-1][1]
        is_repeated = count >= config["flags"]["partial_payment_medium_count"]
        days = ", ".join(str(day) for _, day in missing.index)
        flags.append(
            make_flag(
                "PARTIAL_PAYMENT",
                "medium" if is_repeated else "low",
                code,
                last_day,
                f"{count} versement(s) incomplet(s) : il manque {format_xof(int(missing.sum()))} F "
                f"au total, dernier cas le {format_date(last_day)}.",
                f"{count} incomplete payment(s): {english.format_xof(int(missing.sum()))} F missing "
                f"in total, last case on {english.format_date(last_day)}.",
                f"ledger: paid less than the daily rate on {days}",
                code,
                vehicles[code],
            )
        )
    return flags


def unmatched_flags(unmatched: pd.DataFrame, cash: pd.DataFrame) -> list[dict]:
    """UNMATCHED_PAYMENT: money received that no rule links to a driver."""
    flags = [
        make_flag(
            "UNMATCHED_PAYMENT",
            "medium",
            row.txn_id,
            row.timestamp.date(),
            f"Paiement Wave de {format_xof(row.amount)} F reçu le "
            f"{format_date(row.timestamp.date())} de {row.counterparty_name} "
            f"({row.counterparty_mobile}) : chauffeur inconnu.",
            f"Wave payment of {english.format_xof(row.amount)} F received on "
            f"{english.format_date(row.timestamp.date())} from {row.counterparty_name} "
            f"({row.counterparty_mobile}): unknown driver.",
            f"wave {row.txn_id}: reason {row.payment_reason!r}",
        )
        for row in unmatched.itertuples()
    ]
    for row in cash[cash["status"] == "to_review"].itertuples():
        flags.append(
            make_flag(
                "UNMATCHED_PAYMENT",
                "medium",
                row.event_id,
                row.timestamp.date(),
                f"Message de caisse à clarifier : « {row.message} »",
                f"Cash message to clarify: \"{row.message}\"",
                f"whatsapp {row.event_id}: {row.note}",
                row.driver_code,
            )
        )
    return flags


def conflict_flags(wave_payments: pd.DataFrame) -> list[dict]:
    """CODE_PHONE_CONFLICT: the code written and the payer's phone point to two drivers."""
    conflicts = wave_payments[wave_payments["note"].str.contains("the phone belongs to")]
    flags = []
    for row in conflicts.itertuples():
        is_corrected = row.match_rule == "correction"
        state = "corrigé à la main" if is_corrected else "à vérifier"
        state_en = "corrected by hand" if is_corrected else "to be checked"
        flags.append(
            make_flag(
                "CODE_PHONE_CONFLICT",
                "low" if is_corrected else "medium",
                row.txn_id,
                row.timestamp.date(),
                f"Le code écrit et le numéro du payeur ne correspondent pas "
                f"({format_xof(row.amount)} F de {row.counterparty_name} le "
                f"{format_date(row.timestamp.date())}). Crédité à {row.driver_code}, {state}.",
                f"The code written and the payer's phone do not match "
                f"({english.format_xof(row.amount)} F from {row.counterparty_name} on "
                f"{english.format_date(row.timestamp.date())}). "
                f"Credited to {row.driver_code}, {state_en}.",
                f"wave {row.txn_id}: {row.note}",
                row.driver_code,
            )
        )
    return flags


def claim_flags(
    claims: pd.DataFrame, ledger: pd.DataFrame, drivers: pd.DataFrame
) -> list[dict]:
    """UNVERIFIED_CLAIM: a payment announced on WhatsApp that Wave does not show."""
    names = dict(zip(drivers["driver_code"], drivers["full_name"]))
    received = set(zip(ledger["driver_code"], ledger["timestamp"].dt.date, ledger["amount"]))
    flags = []
    for claim in claims.itertuples():
        if (claim.driver_code, claim.claimed_date, claim.amount) in received:
            continue
        amount = "montant inconnu" if pd.isna(claim.amount) else f"{format_xof(claim.amount)} F"
        amount_en = (
            "unknown amount" if pd.isna(claim.amount) else f"{english.format_xof(claim.amount)} F"
        )
        flags.append(
            make_flag(
                "UNVERIFIED_CLAIM",
                "medium",
                claim.driver_code or claim.event_id,
                claim.claimed_date,
                f"Paiement annoncé par {names.get(claim.driver_code, 'un chauffeur inconnu')} "
                f"({amount} le {format_date(claim.claimed_date)}) introuvable dans Wave. Demander le reçu au chauffeur.",
                f"Payment announced by {names.get(claim.driver_code, 'an unknown driver')} "
                f"({amount_en} on {english.format_date(claim.claimed_date)}) not found in Wave. "
                "Ask the driver for the receipt.",
                f"whatsapp {claim.timestamp}: {claim.message}",
                claim.driver_code,
            )
        )
    return flags


def unverified_downtime_flags(waivers: pd.DataFrame, trips: dict[tuple, int]) -> list[dict]:
    """UNVERIFIED_DOWNTIME: one flag per driver whose downtime ops never confirmed."""
    unverified = waivers[waivers["evidence"].str.contains("UNVERIFIED_DOWNTIME")]
    flags = []
    for (code, vehicle), days in unverified.groupby(["driver_code", "vehicle_code"]):
        first, last = days["date"].min(), days["date"].max()
        count = sum(trips.get((vehicle, day), 0) for day in days["date"])
        flags.append(
            make_flag(
                "UNVERIFIED_DOWNTIME",
                "high" if count else "medium",
                code,
                first,
                f"Panne déclarée par le chauffeur du {format_date(first)} au {format_date(last)}, "
                f"jamais constatée. Yango montre {count} courses sur ces jours.",
                f"Breakdown reported by the driver from {english.format_date(first)} to "
                f"{english.format_date(last)}, never confirmed. "
                f"Yango shows {count} trips on these days.",
                f"waivers: {days['evidence'].iloc[0]}",
                code,
                vehicle,
            )
        )
    return flags


def unpaid_driving_runs(due_days: list[date], driven: set[date], paid: set[date]) -> list[list]:
    """Return the runs of consecutive due days that were driven but not paid on the day."""
    runs, current = [], []
    for day in due_days:
        if day in driven and day not in paid:
            current.append(day)
        else:
            runs.append(current)
            current = []
    return [run for run in [*runs, current] if run]


def driving_without_paying_flags(
    obligations: pd.DataFrame,
    ledger: pd.DataFrame,
    balances: pd.DataFrame,
    trips: dict[tuple, int],
    config: dict,
) -> list[dict]:
    """NO_PAYMENT_WHILE_DRIVING: an active driver who owes drove days in a row unpaid."""
    rules = config["flags"]
    flags = []
    active_and_owing = (balances["status"] == "active") & (balances["balance"] > 0)
    for row in balances[active_and_owing].itertuples():
        code = row.driver_code
        due = obligations[(obligations["driver_code"] == code) & (obligations["amount_due"] > 0)]
        driven = {day for day in due["date"] if (row.vehicle, day) in trips}
        paid = set(ledger.loc[ledger["driver_code"] == code, "timestamp"].dt.date)
        for run in unpaid_driving_runs(due["date"].tolist(), driven, paid):
            if len(run) < rules["unpaid_driving_days"]:
                continue
            count = sum(trips[(row.vehicle, day)] for day in run)
            flags.append(
                make_flag(
                    "NO_PAYMENT_WHILE_DRIVING",
                    "high" if len(run) >= rules["unpaid_driving_high_days"] else "medium",
                    code,
                    run[0],
                    f"{row.name} a roulé {len(run)} jours de suite sans verser "
                    f"({count} courses du {format_date(run[0])} au {format_date(run[-1])}).",
                    f"{row.name} drove {len(run)} days in a row without paying "
                    f"({count} trips from {english.format_date(run[0])} to "
                    f"{english.format_date(run[-1])}).",
                    f"yango: trips on {', '.join(map(str, run))}; no payment in ledger those days",
                    code,
                    row.vehicle,
                )
            )
    return flags


def document_flags(
    vehicles: pd.DataFrame, drivers: pd.DataFrame, downtime: pd.DataFrame, config: dict
) -> list[dict]:
    """DOCUMENT_ISSUE: insurance close to its end, missing vehicle document or Yango ID."""
    rules, report_date = config["flags"], config["report_cutoff"].date()
    limit = report_date + timedelta(days=rules["insurance_warning_days"])
    flags = [
        make_flag(
            "DOCUMENT_ISSUE",
            "high",
            row.vehicle_code,
            row.insurance_valid_until,
            f"Assurance du véhicule {row.vehicle_code} ({row.plate}) valable jusqu'au "
            f"{format_date(row.insurance_valid_until)} : à renouveler.",
            f"Insurance of vehicle {row.vehicle_code} ({row.plate}) valid until "
            f"{english.format_date(row.insurance_valid_until)}: to be renewed.",
            f"vehicles.csv {row.vehicle_code}: insurance_valid_until",
            vehicle_code=row.vehicle_code,
        )
        for row in vehicles[vehicles["insurance_valid_until"] <= limit].itertuples()
    ]
    for event in downtime.itertuples():
        if rules["missing_document_keyword"] in fold_text(event.comment):
            flags.append(
                make_flag(
                    "DOCUMENT_ISSUE",
                    "medium",
                    event.vehicle_code,
                    event.start_date,
                    f"Document absent du dossier du véhicule {event.vehicle_code} "
                    "(mise en fourrière). Vérifier qu'il est de nouveau à bord.",
                    f"Document missing from the file of vehicle {event.vehicle_code} "
                    "(impounded). Check that it is back in the car.",
                    f"downtime_log {event.event_id}: {event.comment}",
                    vehicle_code=event.vehicle_code,
                )
            )
    for row in drivers[(drivers["status"] == "active") & drivers["yango_driver_id"].isna()].itertuples():
        flags.append(
            make_flag(
                "DOCUMENT_ISSUE",
                "low",
                row.driver_code,
                report_date,
                f"Identifiant Yango de {row.full_name} absent du registre des chauffeurs.",
                f"Yango ID of {row.full_name} missing from the driver register.",
                f"drivers.csv {row.driver_code}: yango_driver_id is empty",
                row.driver_code,
            )
        )
    return flags


def assumption_flags(assumptions: pd.DataFrame) -> list[dict]:
    """LOW_CONFIDENCE_ASSUMPTION: decisions a person should confirm."""
    return [
        make_flag(
            "LOW_CONFIDENCE_ASSUMPTION",
            "medium",
            row.assumption_id,
            row.date,
            row.detail_fr,
            row.detail_en,
            f"ASSUMPTIONS.md {row.assumption_id}",
            None if pd.isna(row.driver_code) else row.driver_code,
        )
        for row in assumptions.itertuples()
    ]


def build_flag_table(flags: list[dict]) -> pd.DataFrame:
    """Return the flags as a table, most severe first. Fail if two flags share an ID."""
    table = pd.DataFrame(flags, columns=FLAG_COLUMNS)
    if table["id"].duplicated().any():
        raise ValueError(f"Duplicate flag IDs: {table.loc[table['id'].duplicated(), 'id'].tolist()}")
    order = table["severity"].map(SEVERITY_ORDER)
    return (
        table.assign(order=order)
        .sort_values(["order", "type", "id"], ignore_index=True)
        .drop(columns="order")
    )


def open_flags(flags: pd.DataFrame, resolutions: pd.DataFrame) -> pd.DataFrame:
    """Return the flags that ops has not resolved yet."""
    return flags[~flags["id"].isin(resolutions["flag_id"])].reset_index(drop=True)
