from io import BytesIO
from pathlib import Path
from shutil import copytree

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from fleet.export import build_workbook
from fleet.manual import assign_payment, resolve_flag
from fleet.pipeline import compute
from fleet.uploads import WAVE_FILE, active_input_dir, install_uploads, remove_uploads

APP = str(Path(__file__).parents[1] / "app.py")


@pytest.fixture
def manual_dir(tmp_path, input_dir):
    """A copy of data/manual that a test may change."""
    return Path(copytree(input_dir.parent / "manual", tmp_path / "manual"))


HEADERS = {
    "today": ("Point du lundi 22/02/2027", "Report of Monday 22 Feb 2027"),
    "drivers": ("Chauffeurs", "Drivers"),
    "review": ("À vérifier", "To check"),
    "reminders": ("Relances", "Reminders"),
    "import": ("Importer", "Import"),
}


def open_app(language):
    """Open the app from a link such as ?language=English."""
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["language"] = language
    return app.run()


@pytest.mark.parametrize("page", HEADERS)
@pytest.mark.parametrize("position, language", [(0, "Français"), (1, "English")])
def test_every_page_opens(page, position, language):
    app = open_app(language)
    app.radio(key="page").set_value(page).run()
    assert not app.exception
    assert app.header[0].value == HEADERS[page][position]


def test_changing_the_language_keeps_the_page():
    app = open_app("Français")
    app.radio(key="page").set_value("reminders").run()
    app.button_group(key="language").set_value("en").run()
    assert app.header[0].value == "Reminders"


def test_english_totals():
    app = open_app("English")
    assert {metric.label: metric.value for metric in app.metric}["Total unpaid"] == "321,000 F"


def test_results_are_visible_without_a_click():
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert "Démo – données synthétiques du 1 au 21 février 2027" in app.info[0].value
    assert {metric.label: metric.value for metric in app.metric}["Total des impayés"] == "321 000 F"


def test_assigning_a_payment_changes_the_balance(manual_dir, input_dir, config):
    assign_payment(manual_dir, "T_DPBC2ZTDETKJLT", "LBP-18", "Confirmé, par téléphone")
    results = compute(input_dir, manual_dir, config)
    assert results["unmatched_wave"].empty
    assert results["balances"].set_index("driver_code").at["LBP-18", "balance"] == 22000


def test_resolving_the_claim_releases_the_reminder(manual_dir, input_dir, config):
    resolve_flag(manual_dir, "UNVERIFIED_CLAIM-LBP-05-20270217", "Pas de reçu")
    results = compute(input_dir, manual_dir, config)
    assert "UNVERIFIED_CLAIM" not in set(results["flags"]["type"])
    reminders = results["reminders"].set_index("driver_code")
    assert reminders.at["LBP-05", "status"] == "draft"


def test_decisions_need_a_note(manual_dir):
    with pytest.raises(ValueError, match="reason"):
        assign_payment(manual_dir, "T_X", "LBP-01", " ")
    with pytest.raises(ValueError, match="note"):
        resolve_flag(manual_dir, "X", "")


def test_upload_then_back_to_the_reference(tmp_path, input_dir, manual_dir, config):
    uploads = tmp_path / "uploads"
    lines = (input_dir / WAVE_FILE).read_text(encoding="utf-8").splitlines()
    without_last = "\n".join(lines[:-1]).encode()
    install_uploads({WAVE_FILE: without_last}, input_dir, uploads, manual_dir, config)
    results = compute(active_input_dir(input_dir, uploads), manual_dir, config)
    assert results["balances"].set_index("driver_code").at["LBP-20", "balance"] == 14000
    remove_uploads(uploads)
    assert active_input_dir(input_dir, uploads) == input_dir


def test_bad_upload_changes_nothing(tmp_path, input_dir, manual_dir, config):
    uploads = tmp_path / "uploads"
    with pytest.raises(ValueError, match="Missing columns"):
        install_uploads({WAVE_FILE: b"a,b\n1,2\n"}, input_dir, uploads, manual_dir, config)
    assert not uploads.exists()


@pytest.mark.parametrize("language, column", [("fr", "Rubrique"), ("en", "Section")])
def test_workbook_has_the_four_sheets(results, language, column):
    sheets = pd.read_excel(BytesIO(build_workbook(results, language)), sheet_name=None)
    assert list(sheets) == ["balances", "summary", "flags", "reminders"]
    assert sheets["balances"]["balance"].sum() == results["balances"]["balance"].sum()
    assert sheets["summary"].columns[0] == column
