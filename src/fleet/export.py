"""Build the Excel workbook that ops downloads."""

from io import BytesIO

import pandas as pd


LABELS = {
    "fr": {
        "wave": "Encaissé Wave",
        "cash": "Encaissé espèces",
        "owed": "Impayés",
        "drivers": "chauffeurs",
        "top": "Top 5 des dettes",
        "idle": "Véhicule à l'arrêt",
        "verify": "À vérifier",
        "action": "Action du jour",
        "columns": ["Rubrique", "Détail", "Montant (F)"],
    },
    "en": {
        "wave": "Received by Wave",
        "cash": "Received in cash",
        "owed": "Unpaid",
        "drivers": "drivers",
        "top": "Top 5 debts",
        "idle": "Idle vehicle",
        "verify": "To check",
        "action": "Action of the day",
        "columns": ["Section", "Detail", "Amount (F)"],
    },
}


def summary_table(summary: dict, language: str) -> pd.DataFrame:
    """Return the daily summary as rows (section, detail, amount)."""
    labels = LABELS[language]
    rows = []
    for title in ("yesterday", "last_working_day"):
        day = summary[title]
        rows.append((labels["wave"], day["date"], day["wave"]))
        rows.append((labels["cash"], day["date"], day["cash"]))
    rows.append((labels["owed"], f"{summary['drivers_owing']} {labels['drivers']}", summary["total_owed"]))
    rows += [(labels["top"], debt["name"], debt["balance"]) for debt in summary["top_debts"]]
    rows += [
        (labels["idle"], f"{car['vehicle']} ({car['driver']}) : {car[f'reason_{language}']}", None)
        for car in summary["idle_vehicles"]
    ]
    rows += [(labels["verify"], case[f"detail_{language}"], None) for case in summary["to_verify"]]
    rows += [(labels["action"], action[f"text_{language}"], None) for action in summary["actions"]]
    return pd.DataFrame(rows, columns=labels["columns"])


def build_workbook(results: dict, language: str) -> bytes:
    """Return an Excel file with the balances, summary, flags and reminders."""
    sheets = {
        "balances": results["balances"],
        "summary": summary_table(results["summary"], language),
        "flags": results["flags"],
        "reminders": results["reminders"],
    }
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, table in sheets.items():
            table.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "A2"
            for column in sheet.columns:
                longest = max(len(str(cell.value or "")) for cell in column)
                sheet.column_dimensions[column[0].column_letter].width = min(longest + 2, 60)
    return buffer.getvalue()
