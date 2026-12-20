"""Ops interface in French. It shows the results of the engine and records ops decisions."""

import pandas as pd
import streamlit as st

from fleet.config import load_config
from fleet.export import build_workbook
from fleet.french import format_date, format_days, format_weekday, format_xof
from fleet.manual import assign_payment, resolve_flag
from fleet.pipeline import INPUT_DIR, MANUAL_DIR, PROJECT_DIR, compute
from fleet.reminders import STATUS_ON_HOLD
from fleet.uploads import (
    WAVE_FILE,
    WHATSAPP_FILE,
    active_input_dir,
    install_uploads,
    remove_uploads,
)

UPLOADS_DIR = PROJECT_DIR / "data" / "uploads"
SEVERITIES = {"high": "Urgent", "medium": "À suivre", "low": "Pour information"}
FLAG_TYPES = {
    "OVERDUE": "Retard de paiement",
    "PARTIAL_PAYMENT": "Versement incomplet",
    "UNMATCHED_PAYMENT": "Paiement non identifié",
    "CODE_PHONE_CONFLICT": "Code et téléphone différents",
    "UNVERIFIED_CLAIM": "Paiement annoncé, non trouvé",
    "UNVERIFIED_DOWNTIME": "Panne non vérifiée",
    "LEFT_WITH_DEBT": "Parti avec une dette",
    "NO_PAYMENT_WHILE_DRIVING": "Roule sans verser",
    "DOCUMENT_ISSUE": "Document à compléter",
    "LOW_CONFIDENCE_ASSUMPTION": "Décision à confirmer",
}
TONES = {
    "rappel_amical": "Rappel amical",
    "relance": "Relance",
    "dernier_avertissement": "Dernier avertissement",
    "ancien_chauffeur": "Ancien chauffeur",
}
ZERO_REASONS = {
    "": "",
    "sunday": "Dimanche",
    "holiday": "Jour férié",
    "not_active": "Hors contrat",
    "waived": "Non dû (véhicule à l'arrêt)",
    "after_period": "Après la période",
}


@st.cache_data(show_spinner="Calcul en cours…")
def load_results() -> dict:
    """Run the engine on the active files."""
    config = load_config(PROJECT_DIR / "config.yaml")
    return compute(active_input_dir(INPUT_DIR, UPLOADS_DIR), MANUAL_DIR, config)


def recompute(message: str) -> None:
    """Run the engine again and show a message on the refreshed page."""
    load_results.clear()
    st.session_state["message"] = message
    st.rerun()


def show_table(table: pd.DataFrame, money: list[str], **options) -> None:
    """Show a table with French amounts. Columns stay sortable."""
    st.dataframe(
        table.style.format(format_xof, subset=money),
        hide_index=True,
        width="stretch",
        **options,
    )


def show_collected(title: str, day: dict) -> None:
    """Show what was received on one day."""
    st.markdown(f"**{title}** · {format_weekday(day['date'])}")
    wave, cash = st.columns(2)
    wave.metric("Wave", f"{format_xof(day['wave'])} F")
    cash.metric("Espèces", f"{format_xof(day['cash'])} F")


def page_today(results: dict) -> None:
    """Daily summary."""
    summary = results["summary"]
    st.header(f"Point du {format_weekday(summary['report_date'])}")
    owed, owing = st.columns(2)
    owed.metric("Total des impayés", f"{format_xof(summary['total_owed'])} F")
    owing.metric("Chauffeurs en retard", summary["drivers_owing"])

    left, right = st.columns(2)
    with left.container(border=True):
        show_collected("Encaissé hier", summary["yesterday"])
    with right.container(border=True):
        show_collected("Encaissé le dernier jour ouvré", summary["last_working_day"])

    st.subheader("Actions du jour")
    for action in summary["actions"]:
        color = "red" if action["severity"] == "high" else "orange"
        st.markdown(f":{color}-badge[{SEVERITIES[action['severity']]}] {action['text']}")

    left, right = st.columns(2)
    with left:
        st.subheader("Top 5 des dettes")
        for debt in summary["top_debts"]:
            st.markdown(
                f"- **{debt['name']}** ({debt['driver_code']}) : {format_xof(debt['balance'])} F, "
                f"{format_days(debt['days_behind'])}"
            )
    with right:
        st.subheader("Véhicules à l'arrêt")
        for car in summary["idle_vehicles"]:
            st.markdown(f"- **{car['vehicle']}** ({car['driver']}) : {car['reason']}")
        if not summary["idle_vehicles"]:
            st.write("Aucun")
        st.subheader("Paiements à vérifier")
        for detail in summary["to_verify"]:
            st.markdown(f"- {detail}")
        if not summary["to_verify"]:
            st.write("Aucun")


def page_drivers(results: dict) -> None:
    """Balances and the day-by-day account of one driver."""
    st.header("Chauffeurs")
    balances = results["balances"]
    choice = st.radio("Afficher", ["Tous", "Doivent de l'argent", "À jour ou en avance"], horizontal=True)
    if choice == "Doivent de l'argent":
        balances = balances[balances["balance"] > 0]
    elif choice == "À jour ou en avance":
        balances = balances[balances["balance"] <= 0]
    search = st.text_input("Chercher un nom, un code ou un véhicule")
    if search:
        text = balances["driver_code"] + " " + balances["name"] + " " + balances["vehicle"]
        balances = balances[text.str.contains(search, case=False, regex=False)]
    table = balances.sort_values("balance", ascending=False).rename(
        columns={
            "driver_code": "Code",
            "name": "Nom",
            "vehicle": "Véhicule",
            "opening": "Solde au 31/01",
            "due_period": "Dû",
            "received": "Reçu",
            "balance": "Solde",
            "days_behind": "Jours de retard",
            "oldest_unpaid_date": "Impayé depuis le",
            "status": "Statut",
        }
    )
    table["Statut"] = table["Statut"].map({"active": "Actif", "left": "Parti"})
    st.caption("Solde positif : le chauffeur doit de l'argent. Solde négatif : il est en avance.")
    show_table(
        table[
            ["Nom", "Solde", "Jours de retard", "Code", "Véhicule", "Impayé depuis le"]
            + ["Solde au 31/01", "Dû", "Reçu", "Statut"]
        ],
        ["Solde", "Solde au 31/01", "Dû", "Reçu"],
        column_config={
            "Jours de retard": st.column_config.NumberColumn(format="%.1f"),
            "Impayé depuis le": st.column_config.DateColumn(format="DD/MM/YYYY"),
        },
    )

    st.subheader("Détail jour par jour")
    names = results["balances"].set_index("driver_code")["name"]
    code = st.selectbox("Chauffeur", names.index, format_func=lambda c: f"{names[c]} ({c})")
    statement = results["statement"]
    days = statement[statement["driver_code"] == code].drop(columns="driver_code")
    days = days.assign(reason_zero=days["reason_zero"].map(ZERO_REASONS)).rename(
        columns={
            "date": "Date",
            "due": "Dû",
            "reason_zero": "Remarque",
            "wave": "Wave",
            "cash": "Espèces",
            "balance": "Solde",
        }
    )
    opening = results["balances"].set_index("driver_code").at[code, "opening"]
    st.caption(f"Solde au 31/01 : {format_xof(opening)} F")
    show_table(
        days,
        ["Dû", "Wave", "Espèces", "Solde"],
        column_config={"Date": st.column_config.DateColumn(format="DD/MM/YYYY")},
    )


def show_unmatched(results: dict) -> None:
    """Let ops assign each unidentified payment to a driver."""
    st.subheader("Paiements non identifiés")
    names = results["balances"].set_index("driver_code")["name"]
    for payment in results["unmatched_wave"].itertuples():
        with st.form(f"assign-{payment.txn_id}", border=True):
            st.markdown(
                f"**{format_xof(payment.amount)} F** reçus le "
                f"{format_date(payment.timestamp.date())} de **{payment.counterparty_name}** "
                f"({payment.counterparty_mobile})"
            )
            st.caption(f"Message : {payment.payment_reason or 'aucun'} · {payment.txn_id}")
            code = st.selectbox(
                "Chauffeur",
                names.index,
                index=None,
                format_func=lambda c: f"{names[c]} ({c})",
                placeholder="Choisir un chauffeur",
            )
            reason = st.text_input("Comment le savez-vous ?")
            if st.form_submit_button("Attribuer ce paiement"):
                if code is None or not reason.strip():
                    st.error("Choisissez un chauffeur et indiquez la raison.")
                else:
                    assign_payment(MANUAL_DIR, payment.txn_id, code, reason)
                    recompute(f"Paiement attribué à {names[code]}. Soldes recalculés.")
    if results["unmatched_wave"].empty:
        st.success("Tous les paiements sont identifiés.")


def show_flags(results: dict) -> None:
    """Let ops read and close the flags."""
    st.subheader("Alertes")
    flags = results["flags"]
    chosen = st.multiselect(
        "Types d'alerte",
        sorted(flags["type"].unique()),
        format_func=FLAG_TYPES.get,
        placeholder="Toutes les alertes",
    )
    if chosen:
        flags = flags[flags["type"].isin(chosen)]
    for flag in flags.itertuples():
        title = f"{SEVERITIES[flag.severity]} · {FLAG_TYPES[flag.type]} · {flag.detail_fr}"
        with st.expander(title):
            st.caption(f"Preuve : {flag.evidence}")
            with st.form(f"resolve-{flag.id}", border=False):
                note = st.text_input("Qu'avez-vous fait ?")
                if st.form_submit_button("Marquer comme traité"):
                    if not note.strip():
                        st.error("Indiquez ce qui a été fait.")
                    else:
                        resolve_flag(MANUAL_DIR, flag.id, note)
                        recompute("Alerte traitée.")
    if flags.empty:
        st.success("Aucune alerte.")


def page_review(results: dict) -> None:
    """Unmatched payments and flags."""
    st.header("À vérifier")
    show_unmatched(results)
    show_flags(results)


def page_reminders(results: dict) -> None:
    """Reminder drafts to copy."""
    st.header("Relances")
    st.caption("Brouillons à copier dans WhatsApp. Rien n'est envoyé automatiquement.")
    for reminder in results["reminders"].itertuples():
        with st.container(border=True):
            st.markdown(f"**{reminder.name}** · {reminder.phone} · {TONES[reminder.tone]}")
            if reminder.status == STATUS_ON_HOLD:
                st.warning("À vérifier avant envoi : un point est contesté ou non confirmé.")
            st.code(reminder.message, language=None, wrap_lines=True)


def page_import() -> None:
    """Upload new exports and recompute."""
    st.header("Importer")
    st.write("Ajoutez un nouvel export, puis cliquez sur **Recalculer**.")
    wave = st.file_uploader("Export Wave Business (CSV)", type="csv")
    whatsapp = st.file_uploader("Export du groupe WhatsApp (TXT)", type="txt")
    if st.button("Recalculer", type="primary", disabled=wave is None and whatsapp is None):
        uploads = {WAVE_FILE: wave, WHATSAPP_FILE: whatsapp}
        files = {name: file.getvalue() for name, file in uploads.items() if file is not None}
        config = load_config(PROJECT_DIR / "config.yaml")
        try:
            install_uploads(files, INPUT_DIR, UPLOADS_DIR, MANUAL_DIR, config)
        except ValueError as error:
            st.error(f"Fichier refusé, rien n'a changé. Détail : {error}")
        else:
            recompute("Fichiers importés. Soldes recalculés.")
    if UPLOADS_DIR.exists() and st.button("Revenir aux données de démonstration"):
        remove_uploads(UPLOADS_DIR)
        recompute("Données de démonstration rétablies.")
    st.info(
        "Sur la version en ligne, les imports et les décisions sont effacés "
        "quand l'application redémarre."
    )


def main() -> None:
    st.set_page_config(page_title="LBP Flotte", layout="wide")
    st.info("Démo – données synthétiques du 1 au 21 février 2027")
    if UPLOADS_DIR.exists():
        st.warning("Les soldes affichés viennent de fichiers importés.")
    if "message" in st.session_state:
        st.success(st.session_state.pop("message"))

    results = load_results()
    pages = {
        "Aujourd'hui": lambda: page_today(results),
        "Chauffeurs": lambda: page_drivers(results),
        "À vérifier": lambda: page_review(results),
        "Relances": lambda: page_reminders(results),
        "Importer": page_import,
    }
    page = st.radio("Page", list(pages), horizontal=True, label_visibility="collapsed")
    pages[page]()
    st.divider()
    st.download_button(
        "Télécharger Excel",
        build_workbook(results),
        file_name=f"lbp_flotte_{results['summary']['report_date']}.xlsx",
    )


main()
