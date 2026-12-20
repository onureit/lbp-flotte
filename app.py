"""Ops interface in French and English. It shows the results of the engine and records ops decisions."""

import pandas as pd
import streamlit as st

from fleet import english, french
from fleet.config import load_config
from fleet.export import build_workbook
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
LANGUAGES = {"fr": "Français", "en": "English"}
FORMATS = {"fr": french, "en": english}

# Labels are (French, English).
SEVERITIES = {
    "high": ("Urgent", "Urgent"),
    "medium": ("À suivre", "To follow up"),
    "low": ("Pour information", "For information"),
}
FLAG_TYPES = {
    "OVERDUE": ("Retard de paiement", "Late payment"),
    "PARTIAL_PAYMENT": ("Versement incomplet", "Incomplete payment"),
    "UNMATCHED_PAYMENT": ("Paiement non identifié", "Unidentified payment"),
    "CODE_PHONE_CONFLICT": ("Code et téléphone différents", "Code and phone do not match"),
    "UNVERIFIED_CLAIM": ("Paiement annoncé, non trouvé", "Payment announced, not found"),
    "UNVERIFIED_DOWNTIME": ("Panne non vérifiée", "Breakdown not verified"),
    "LEFT_WITH_DEBT": ("Parti avec une dette", "Left with a debt"),
    "NO_PAYMENT_WHILE_DRIVING": ("Roule sans verser", "Driving without paying"),
    "DOCUMENT_ISSUE": ("Document à compléter", "Document to complete"),
    "LOW_CONFIDENCE_ASSUMPTION": ("Décision à confirmer", "Decision to confirm"),
}
TONES = {
    "rappel_amical": ("Rappel amical", "Friendly reminder"),
    "relance": ("Relance", "Reminder"),
    "dernier_avertissement": ("Dernier avertissement", "Final warning"),
    "ancien_chauffeur": ("Ancien chauffeur", "Former driver"),
}
ZERO_REASONS = {
    "": ("", ""),
    "sunday": ("Dimanche", "Sunday"),
    "holiday": ("Jour férié", "Holiday"),
    "not_active": ("Hors contrat", "Outside contract"),
    "waived": ("Non dû (véhicule à l'arrêt)", "Not due (vehicle idle)"),
    "after_period": ("Après la période", "After the period"),
}
DRIVER_STATUSES = {"active": ("Actif", "Active"), "left": ("Parti", "Left")}
DRIVER_FILTERS = {
    "all": ("Tous", "All"),
    "owing": ("Doivent de l'argent", "Owe money"),
    "settled": ("À jour ou en avance", "Up to date or ahead"),
}
PAGES = {
    "today": ("Aujourd'hui", "Today"),
    "drivers": ("Chauffeurs", "Drivers"),
    "review": ("À vérifier", "To check"),
    "reminders": ("Relances", "Reminders"),
    "import": ("Importer", "Import"),
}


def language() -> str:
    """Return the language chosen by the user: fr or en."""
    return st.session_state["language"]


def t(french_text: str, english_text: str) -> str:
    """Return the text in the chosen language."""
    return {"fr": french_text, "en": english_text}[language()]


def money(amount: int) -> str:
    """Return an amount with its thousands separator."""
    return FORMATS[language()].format_xof(amount)


def label_from(labels: dict):
    """Return the function that gives the label of a key in the chosen language."""
    return {key: t(*texts) for key, texts in labels.items()}.get


@st.cache_data(show_spinner="Calcul en cours… / Calculating…")
def load_results() -> dict:
    """Run the engine on the active files."""
    config = load_config(PROJECT_DIR / "config.yaml")
    return compute(active_input_dir(INPUT_DIR, UPLOADS_DIR), MANUAL_DIR, config)


def recompute(message: str) -> None:
    """Run the engine again and show a message on the refreshed page."""
    load_results.clear()
    st.session_state["message"] = message
    st.rerun()


def show_table(table: pd.DataFrame, amounts: list[str], **options) -> None:
    """Show a table with readable amounts. Columns stay sortable."""
    st.dataframe(
        table.style.format(money, subset=amounts),
        hide_index=True,
        width="stretch",
        **options,
    )


def show_collected(title: str, day: dict) -> None:
    """Show what was received on one day."""
    st.markdown(f"**{title}** · {FORMATS[language()].format_weekday(day['date'])}")
    wave, cash = st.columns(2)
    wave.metric("Wave", f"{money(day['wave'])} F")
    cash.metric(t("Espèces", "Cash"), f"{money(day['cash'])} F")


def page_today(results: dict) -> None:
    """Daily summary."""
    summary = results["summary"]
    formats = FORMATS[language()]
    report_date = formats.format_weekday(summary["report_date"])
    st.header(t(f"Point du {report_date}", f"Report of {report_date}"))
    owed, owing = st.columns(2)
    owed.metric(t("Total des impayés", "Total unpaid"), f"{money(summary['total_owed'])} F")
    owing.metric(t("Chauffeurs en retard", "Drivers who owe"), summary["drivers_owing"])

    left, right = st.columns(2)
    with left.container(border=True):
        show_collected(t("Encaissé hier", "Received yesterday"), summary["yesterday"])
    with right.container(border=True):
        show_collected(
            t("Encaissé le dernier jour ouvré", "Received on the last working day"),
            summary["last_working_day"],
        )

    st.subheader(t("Actions du jour", "Actions of the day"))
    for action in summary["actions"]:
        color = "red" if action["severity"] == "high" else "orange"
        severity = t(*SEVERITIES[action["severity"]])
        st.markdown(f":{color}-badge[{severity}] {action[f'text_{language()}']}")

    left, right = st.columns(2)
    with left:
        st.subheader(t("Top 5 des dettes", "Top 5 debts"))
        for debt in summary["top_debts"]:
            st.markdown(
                f"- **{debt['name']}** ({debt['driver_code']}){t(' :', ':')} {money(debt['balance'])} F, "
                f"{formats.format_days(debt['days_behind'])}"
            )
    with right:
        st.subheader(t("Véhicules à l'arrêt", "Idle vehicles"))
        for car in summary["idle_vehicles"]:
            st.markdown(
                f"- **{car['vehicle']}** ({car['driver']}){t(' :', ':')} "
                f"{car[f'reason_{language()}']}"
            )
        if not summary["idle_vehicles"]:
            st.write(t("Aucun", "None"))
        st.subheader(t("Paiements à vérifier", "Payments to check"))
        for case in summary["to_verify"]:
            st.markdown(f"- {case[f'detail_{language()}']}")
        if not summary["to_verify"]:
            st.write(t("Aucun", "None"))


def page_drivers(results: dict) -> None:
    """Balances and the day-by-day account of one driver."""
    st.header(t("Chauffeurs", "Drivers"))
    date_format = t("DD/MM/YYYY", "D MMM YYYY")
    balances = results["balances"]
    choice = st.radio(
        t("Afficher", "Show"),
        list(DRIVER_FILTERS),
        format_func=label_from(DRIVER_FILTERS),
        horizontal=True,
    )
    if choice == "owing":
        balances = balances[balances["balance"] > 0]
    elif choice == "settled":
        balances = balances[balances["balance"] <= 0]
    search = st.text_input(t("Chercher un nom, un code ou un véhicule", "Search for a name, a code or a vehicle"))
    if search:
        text = balances["driver_code"] + " " + balances["name"] + " " + balances["vehicle"]
        balances = balances[text.str.contains(search, case=False, regex=False)]
    table = balances.sort_values("balance", ascending=False)
    table = table.assign(status=table["status"].map(label_from(DRIVER_STATUSES)))
    st.caption(
        t(
            "Solde positif : le chauffeur doit de l'argent. Solde négatif : il est en avance.",
            "Positive balance: the driver owes money. Negative balance: the driver is ahead.",
        )
    )
    show_table(
        table,
        ["balance", "opening", "due_period", "received"],
        column_order=["name", "balance", "days_behind", "driver_code", "vehicle"]
        + ["oldest_unpaid_date", "opening", "due_period", "received", "status"],
        column_config={
            "name": t("Nom", "Name"),
            "balance": t("Solde", "Balance"),
            "days_behind": st.column_config.NumberColumn(
                t("Jours de retard", "Days behind"), format="%.1f"
            ),
            "driver_code": "Code",
            "vehicle": t("Véhicule", "Vehicle"),
            "oldest_unpaid_date": st.column_config.DateColumn(
                t("Impayé depuis le", "Unpaid since"), format=date_format
            ),
            "opening": t("Solde au 31/01", "Opening"),
            "due_period": t("Dû", "Due"),
            "received": t("Reçu", "Received"),
            "status": t("Statut", "Status"),
        },
    )

    st.subheader(t("Détail jour par jour", "Day by day"))
    names = results["balances"].set_index("driver_code")["name"]
    code = st.selectbox(t("Chauffeur", "Driver"), names.index, format_func=lambda c: f"{names[c]} ({c})")
    statement = results["statement"]
    days = statement[statement["driver_code"] == code].drop(columns="driver_code")
    days = days.assign(reason_zero=days["reason_zero"].map(label_from(ZERO_REASONS)))
    opening = results["balances"].set_index("driver_code").at[code, "opening"]
    st.caption(f"{t('Solde au 31/01 :', 'Balance on 31 Jan:')} {money(opening)} F")
    show_table(
        days,
        ["due", "wave", "cash", "balance"],
        column_config={
            "date": st.column_config.DateColumn("Date", format=date_format),
            "due": t("Dû", "Due"),
            "reason_zero": t("Remarque", "Note"),
            "wave": "Wave",
            "cash": t("Espèces", "Cash"),
            "balance": t("Solde", "Balance"),
        },
    )


def show_unmatched(results: dict) -> None:
    """Let ops assign each unidentified payment to a driver."""
    st.subheader(t("Paiements non identifiés", "Unidentified payments"))
    names = results["balances"].set_index("driver_code")["name"]
    for payment in results["unmatched_wave"].itertuples():
        with st.form(f"assign-{payment.txn_id}", border=True):
            st.markdown(
                f"**{money(payment.amount)} F** {t('reçus le', 'received on')} "
                f"{FORMATS[language()].format_date(payment.timestamp.date())} "
                f"{t('de', 'from')} **{payment.counterparty_name}** "
                f"({payment.counterparty_mobile})"
            )
            st.caption(
                f"{t('Message :', 'Message:')} "
                f"{payment.payment_reason or t('aucun', 'none')} · {payment.txn_id}"
            )
            code = st.selectbox(
                t("Chauffeur", "Driver"),
                names.index,
                index=None,
                format_func=lambda c: f"{names[c]} ({c})",
                placeholder=t("Choisir un chauffeur", "Choose a driver"),
            )
            reason = st.text_input(t("Comment le savez-vous ?", "How do you know?"))
            if st.form_submit_button(t("Attribuer ce paiement", "Assign this payment")):
                if code is None or not reason.strip():
                    st.error(
                        t(
                            "Choisissez un chauffeur et indiquez la raison.",
                            "Choose a driver and give the reason.",
                        )
                    )
                else:
                    assign_payment(MANUAL_DIR, payment.txn_id, code, reason)
                    recompute(
                        t(
                            f"Paiement attribué à {names[code]}. Soldes recalculés.",
                            f"Payment assigned to {names[code]}. Balances recomputed.",
                        )
                    )
    if results["unmatched_wave"].empty:
        st.success(t("Tous les paiements sont identifiés.", "All payments are identified."))


def show_flags(results: dict) -> None:
    """Let ops read and close the flags."""
    st.subheader(t("Alertes", "Alerts"))
    flags = results["flags"]
    chosen = st.multiselect(
        t("Types d'alerte", "Alert types"),
        sorted(flags["type"].unique()),
        format_func=label_from(FLAG_TYPES),
        placeholder=t("Toutes les alertes", "All alerts"),
    )
    if chosen:
        flags = flags[flags["type"].isin(chosen)]
    for flag in flags.itertuples():
        detail = t(flag.detail_fr, flag.detail_en)
        title = f"{t(*SEVERITIES[flag.severity])} · {t(*FLAG_TYPES[flag.type])} · {detail}"
        with st.expander(title):
            st.caption(f"{t('Preuve :', 'Evidence:')} {flag.evidence}")
            with st.form(f"resolve-{flag.id}", border=False):
                note = st.text_input(t("Qu'avez-vous fait ?", "What did you do?"))
                if st.form_submit_button(t("Marquer comme traité", "Mark as done")):
                    if not note.strip():
                        st.error(t("Indiquez ce qui a été fait.", "Say what was done."))
                    else:
                        resolve_flag(MANUAL_DIR, flag.id, note)
                        recompute(t("Alerte traitée.", "Alert closed."))
    if flags.empty:
        st.success(t("Aucune alerte.", "No alerts."))


def page_review(results: dict) -> None:
    """Unmatched payments and flags."""
    st.header(t("À vérifier", "To check"))
    show_unmatched(results)
    show_flags(results)


def page_reminders(results: dict) -> None:
    """Reminder drafts to copy."""
    st.header(t("Relances", "Reminders"))
    st.caption(
        t(
            "Brouillons à copier dans WhatsApp. Rien n'est envoyé automatiquement.",
            "Drafts to copy into WhatsApp. Nothing is sent automatically. "
            "Drivers get the French text; the English text is for you.",
        )
    )
    for reminder in results["reminders"].itertuples():
        with st.container(border=True):
            st.markdown(f"**{reminder.name}** · {reminder.phone} · {t(*TONES[reminder.tone])}")
            if reminder.status == STATUS_ON_HOLD:
                st.warning(
                    t(
                        "À vérifier avant envoi : un point est contesté ou non confirmé.",
                        "Check before sending: something is disputed or not confirmed.",
                    )
                )
            st.code(reminder.message, language=None, wrap_lines=True)
            if language() == "en":
                st.caption("English translation")
                st.text(reminder.message_en)


def page_import() -> None:
    """Upload new exports and recompute."""
    st.header(t("Importer", "Import"))
    st.write(
        t(
            "Ajoutez un nouvel export, puis cliquez sur **Recalculer**.",
            "Add a new export, then click **Recompute**.",
        )
    )
    wave = st.file_uploader(t("Export Wave Business (CSV)", "Wave Business export (CSV)"), type="csv")
    whatsapp = st.file_uploader(
        t("Export du groupe WhatsApp (TXT)", "WhatsApp group export (TXT)"), type="txt"
    )
    nothing_added = wave is None and whatsapp is None
    if st.button(t("Recalculer", "Recompute"), type="primary", disabled=nothing_added):
        uploads = {WAVE_FILE: wave, WHATSAPP_FILE: whatsapp}
        files = {name: file.getvalue() for name, file in uploads.items() if file is not None}
        config = load_config(PROJECT_DIR / "config.yaml")
        try:
            install_uploads(files, INPUT_DIR, UPLOADS_DIR, MANUAL_DIR, config)
        except ValueError as error:
            st.error(
                t(
                    f"Fichier refusé, rien n'a changé. Détail : {error}",
                    f"File rejected, nothing has changed. Detail: {error}",
                )
            )
        else:
            recompute(t("Fichiers importés. Soldes recalculés.", "Files imported. Balances recomputed."))
    back_to_demo = t("Revenir aux données de démonstration", "Go back to the demo data")
    if UPLOADS_DIR.exists() and st.button(back_to_demo):
        remove_uploads(UPLOADS_DIR)
        recompute(t("Données de démonstration rétablies.", "Demo data restored."))
    st.info(
        t(
            "Sur la version en ligne, les imports et les décisions sont effacés "
            "quand l'application redémarre.",
            "In the online version, imports and decisions are erased when the app restarts.",
        )
    )


def keep_page() -> None:
    """Send the current page to the browser again, so that its translated label is selected."""
    st.session_state["page"] = st.session_state["page"]


def main() -> None:
    st.set_page_config(page_title="LBP Flotte", layout="wide")
    st.segmented_control(
        "Langue / Language",
        list(LANGUAGES),
        default="fr",
        required=True,
        format_func=LANGUAGES.get,
        key="language",
        on_change=keep_page,
        bind="query-params",
        label_visibility="collapsed",
    )
    st.info(
        t(
            "Démo – données synthétiques du 1 au 21 février 2027",
            "Demo – synthetic data for 1–21 February 2027",
        )
    )
    if UPLOADS_DIR.exists():
        st.warning(
            t(
                "Les soldes affichés viennent de fichiers importés.",
                "The balances shown come from imported files.",
            )
        )
    if "message" in st.session_state:
        st.success(st.session_state.pop("message"))

    results = load_results()
    pages = {
        "today": lambda: page_today(results),
        "drivers": lambda: page_drivers(results),
        "review": lambda: page_review(results),
        "reminders": lambda: page_reminders(results),
        "import": page_import,
    }
    page = st.radio(
        "Page",
        list(pages),
        format_func=label_from(PAGES),
        key="page",
        horizontal=True,
        label_visibility="collapsed",
    )
    pages[page]()
    st.divider()
    st.download_button(
        t("Télécharger Excel", "Download Excel"),
        build_workbook(results, language()),
        file_name=f"lbp_flotte_{results['summary']['report_date']}.xlsx",
    )


main()
