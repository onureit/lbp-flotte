"""Build the daily summary for the ops team. Texts are in French (_fr) and English (_en)."""

from datetime import date, timedelta

import pandas as pd

from fleet import english
from fleet.flags import SEVERITY_ORDER
from fleet.french import format_days, format_weekday, format_xof
from fleet.obligations import is_payable_day

TOP_DEBTS = 5
SEVERITY_LABELS = {"high": "Urgent", "medium": "À suivre"}
REASON_LABELS = {  # (French, English)
    "breakdown": ("panne", "breakdown"),
    "scheduled_maintenance": ("entretien", "maintenance"),
    "company_problem": ("problème côté entreprise", "problem on the company side"),
    "driver_fault": ("accident responsable", "accident caused by the driver"),
    "personal": ("chauffeur absent (raison personnelle)", "driver absent (personal reason)"),
}
UNKNOWN_REASON = ("raison inconnue", "unknown reason")
ACTIONS = {  # (French, English)
    "OVERDUE": ("relancer pour le paiement", "send a payment reminder"),
    "LEFT_WITH_DEBT": ("convenir d'un plan de remboursement", "agree on a repayment plan"),
    "UNVERIFIED_DOWNTIME": ("faire contrôler le véhicule", "have the vehicle inspected"),
    "NO_PAYMENT_WHILE_DRIVING": (
        "demander pourquoi il n'y a pas eu de versement",
        "ask why there was no payment",
    ),
    "UNVERIFIED_CLAIM": ("demander le reçu Wave", "ask for the Wave receipt"),
    "UNMATCHED_PAYMENT": ("identifier le chauffeur", "identify the driver"),
    "PARTIAL_PAYMENT": ("rappeler le montant journalier", "remind them of the daily amount"),
    "CODE_PHONE_CONFLICT": ("confirmer le chauffeur payé", "confirm which driver was paid for"),
    "DOCUMENT_ISSUE": ("compléter le dossier", "complete the file"),
}
TO_VERIFY = ["UNMATCHED_PAYMENT", "UNVERIFIED_CLAIM", "CODE_PHONE_CONFLICT"]


def last_working_day(report_date: date, config: dict) -> date:
    """Return the latest day before the report on which payments were due."""
    day = report_date - timedelta(days=1)
    while not is_payable_day(day, config):
        day -= timedelta(days=1)
    return day


def collected_on(day: date, wave_payments: pd.DataFrame, cash: pd.DataFrame) -> dict:
    """Return what was received that day, matched to a driver or not. Deposits are left out."""
    wave = wave_payments[
        wave_payments["kind"].isin(["daily", "refund"])
        & (wave_payments["timestamp"].dt.date == day)
    ]
    approved = cash[(cash["status"] == "approved") & (cash["timestamp"].dt.date == day)]
    return {"date": day, "wave": int(wave["amount"].sum()), "cash": int(approved["amount"].sum())}


def idle_vehicles(
    day: date,
    report_date: date,
    balances: pd.DataFrame,
    waivers: pd.DataFrame,
    trips: dict[tuple, int],
) -> list[dict]:
    """Return the vehicles of active drivers without any trip on the last working day."""
    reasons = waivers[waivers["date"] == day].set_index("driver_code")["reason"]
    idle = []
    for row in balances[balances["status"] == "active"].itertuples():
        if (row.vehicle, day) in trips or (row.vehicle, report_date) in trips:
            continue
        known = row.driver_code in reasons
        reason_fr, reason_en = REASON_LABELS[reasons[row.driver_code]] if known else UNKNOWN_REASON
        idle.append(
            {
                "vehicle": row.vehicle,
                "driver": row.name,
                "reason_fr": reason_fr,
                "reason_en": reason_en,
            }
        )
    return idle


def list_actions(flags: pd.DataFrame, balances: pd.DataFrame) -> list[dict]:
    """Return one action line per driver or case, most severe and largest debt first."""
    debts = balances.set_index("driver_code")
    useful = flags[flags["type"].isin(ACTIONS) & flags["severity"].isin(SEVERITY_LABELS)]
    subjects = useful["driver_code"].fillna(useful["vehicle_code"]).fillna(useful["id"])
    actions = []
    for _, group in useful.groupby(subjects):
        code = group["driver_code"].iloc[0]
        if code in debts.index:
            balance = int(debts.at[code, "balance"])
            who = f"{debts.at[code, 'name']} ({code})"
            subject_fr = subject_en = f"{who}."
            if balance > 0:
                subject_fr = f"{who} doit {format_xof(balance)} F."
                subject_en = f"{who} owes {english.format_xof(balance)} F."
        else:
            balance = 0
            subject_fr, subject_en = " ".join(group["detail_fr"]), " ".join(group["detail_en"])
        tasks_fr, tasks_en = zip(*(ACTIONS[flag_type] for flag_type in group["type"].unique()))
        actions.append(
            {
                "severity": min(group["severity"], key=SEVERITY_ORDER.get),
                "text_fr": f"{subject_fr} À faire : {', '.join(tasks_fr)}.",
                "text_en": f"{subject_en} To do: {', '.join(tasks_en)}.",
                "balance": balance,
            }
        )
    return sorted(actions, key=lambda row: (SEVERITY_ORDER[row["severity"]], -row["balance"]))


def build_summary(
    wave_payments: pd.DataFrame,
    cash: pd.DataFrame,
    balances: pd.DataFrame,
    waivers: pd.DataFrame,
    flags: pd.DataFrame,
    trips: dict[tuple, int],
    config: dict,
) -> dict:
    """Return the content of the daily summary."""
    report_date = config["report_cutoff"].date()
    working_day = last_working_day(report_date, config)
    owing = balances[balances["balance"] > 0].sort_values(
        ["balance", "driver_code"], ascending=[False, True]
    )
    top = owing.head(TOP_DEBTS)
    return {
        "report_date": report_date,
        "yesterday": collected_on(report_date - timedelta(days=1), wave_payments, cash),
        "last_working_day": collected_on(working_day, wave_payments, cash),
        "total_owed": int(owing["balance"].sum()),
        "drivers_owing": len(owing),
        "top_debts": top[["driver_code", "name", "balance", "days_behind"]].to_dict("records"),
        "idle_vehicles": idle_vehicles(working_day, report_date, balances, waivers, trips),
        "to_verify": flags.loc[
            flags["type"].isin(TO_VERIFY) & (flags["severity"] != "low"),
            ["detail_fr", "detail_en"],
        ].to_dict("records"),
        "actions": list_actions(flags, balances),
    }


def bullets(lines: list[str], empty: str) -> list[str]:
    """Return the lines as a Markdown list, or one line that says there is nothing."""
    return [f"- {line}" for line in lines] or [f"- {empty}"]


def render_collected(title: str, collected: dict) -> list[str]:
    """Return the Markdown lines for one day of collections."""
    total = collected["wave"] + collected["cash"]
    return [
        f"**{title} ({format_weekday(collected['date'])}) : {format_xof(total)} F**",
        "",
        f"- Wave : {format_xof(collected['wave'])} F",
        f"- Espèces : {format_xof(collected['cash'])} F",
        "",
    ]


def render_summary(summary: dict) -> str:
    """Return the summary as Markdown, in French."""
    yesterday, working_day = summary["yesterday"], summary["last_working_day"]
    lines = [f"# Point du {format_weekday(summary['report_date'])}", "", "## Encaissé", ""]
    lines += render_collected("Hier", yesterday)
    if yesterday["date"] != working_day["date"]:
        lines += render_collected("Dernier jour ouvré", working_day)
    lines += [
        "## Impayés",
        "",
        f"**{format_xof(summary['total_owed'])} F** dus par "
        f"**{summary['drivers_owing']} chauffeurs**",
        "",
        "## Top 5 des dettes",
        "",
        "| Chauffeur | Dette (F) | Retard |",
        "| --- | ---: | --- |",
    ]
    lines += [
        f"| {debt['name']} ({debt['driver_code']}) | {format_xof(debt['balance'])} "
        f"| {format_days(debt['days_behind'])} |"
        for debt in summary["top_debts"]
    ]
    idle = [f"{car['vehicle']} ({car['driver']}) : {car['reason_fr']}" for car in summary["idle_vehicles"]]
    lines += ["", "## Véhicules à l'arrêt", "", *bullets(idle, "Aucun")]
    lines += [
        "",
        "## Paiements non identifiés ou à vérifier",
        "",
        *bullets([case["detail_fr"] for case in summary["to_verify"]], "Aucun"),
        "",
        "## Actions du jour",
        "",
    ]
    actions = [
        f"**{SEVERITY_LABELS[action['severity']]}** · {action['text_fr']}"
        for action in summary["actions"]
    ]
    return "\n".join([*lines, *bullets(actions, "Aucune")]) + "\n"
