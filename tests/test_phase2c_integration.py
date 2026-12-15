"""Cross-check the reconciled sources and date evidence without fetching live data."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with (ROOT / path).open(newline="") as f:
        return list(csv.DictReader(f))


def test_reviewed_bse_exceptions():
    old = rows("docs/phase2c_bse_dates.csv")
    evidence = rows("docs/phase2c_bse_evidence.csv")
    assert len(evidence) == len({x["date"] for x in evidence}) == 35
    assert [(r["date"],r["observed_in"]) for r in old] == [(r["date"],r["observed_in"]) for r in evidence]
    assert all(x["source"].startswith("https://") and x["disposition"] for x in evidence)
    assert sum(x["assessment"] == "Diwali Muhurat" and x["observed_in"] == "price_only"
               for x in evidence) == 6
    assert sum(x["assessment"].startswith("Saturday") for x in evidence) == 2


def test_karakas_and_phase_boundary_are_both_present():
    from finastro.pdfref import catalogue, user_rules
    identifiers = {r.id for r in catalogue.RULES}
    assert len([k for k in identifiers if k.startswith("user_k_")]) == 11
    predicate = user_rules._contacts(("Mercury",), True)
    assert len(predicate.boundaries) == 4  # Sun, Mercury, Moon signs and lunar phase
