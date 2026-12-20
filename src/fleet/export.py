"""Build the Excel workbook that ops downloads."""

from io import BytesIO

import pandas as pd


def summary_table(summary: dict) -> pd.DataFrame:
    """Return the daily summary as rows (section, detail, amount)."""
    rows = []
    for title in ("yesterday", "last_working_day"):
        day = summary[title]
        rows.append(("Encaissé Wave", day["date"], day["wave"]))
        rows.append(("Encaissé espèces", day["date"], day["cash"]))
    rows.append(("Impayés", f"{summary['drivers_owing']} chauffeurs", summary["total_owed"]))
    rows += [("Top 5 des dettes", debt["name"], debt["balance"]) for debt in summary["top_debts"]]
    rows += [
        ("Véhicule à l'arrêt", f"{car['vehicle']} ({car['driver']}) : {car['reason']}", None)
        for car in summary["idle_vehicles"]
    ]
    rows += [("À vérifier", detail, None) for detail in summary["to_verify"]]
    rows += [("Action du jour", action["text"], None) for action in summary["actions"]]
    return pd.DataFrame(rows, columns=["Rubrique", "Détail", "Montant (F)"])


def build_workbook(results: dict) -> bytes:
    """Return an Excel file with the balances, summary, flags and reminders."""
    sheets = {
        "balances": results["balances"],
        "summary": summary_table(results["summary"]),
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
