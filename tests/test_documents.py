import csv
import re
import runpy
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_independent_verification_agrees():
    script = runpy.run_path(str(ROOT / "scripts" / "verify_balances.py"))
    assert script["recompute"]() == script["engine_results"]()


def test_low_confidence_assumptions_match_the_document():
    text = (ROOT / "ASSUMPTIONS.md").read_text(encoding="utf-8")
    documented = re.findall(r"^\| (A-\d+) .*\*\*Low\*\* \|$", text, flags=re.MULTILINE)
    with (ROOT / "data/manual/low_confidence_assumptions.csv").open(encoding="utf-8") as file:
        flagged = [row["assumption_id"] for row in csv.DictReader(file)]
    assert documented == flagged
