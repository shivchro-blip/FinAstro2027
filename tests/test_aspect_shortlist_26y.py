"""tools/aspect_shortlist_26y.py must count the 14-18 Dec 2026 week exactly as tools/week_aspect_scan.py did."""
import datetime as dt
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("asl", ROOT / "tools" / "aspect_shortlist_26y.py")
asl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(asl)


def test_week_counts_match_the_week_scan():
    asl.E.init()
    f = asl.features([dt.date(2026, 12, d) for d in (14, 15, 16, 17, 18)])
    got = {k: v.tolist() for k, v in f.items()}
    assert got == {"A1": [0, 3, 0, 3, 2], "A2": [0, 1, 0, 3, 0], "A3": [1, 3, 1, 3, 0], "A4": [0, 4, 0, 3, 2],
                   "A5": [1, 3, 0, 2, 1], "A6": [3, 5, 1, 4, 2], "A7": [1, 0, 1, 0, 1]}


def test_selection_week_is_excluded():
    rows = asl.rows_for("gold_GC_F")
    assert rows and max(r["date"] for r in rows) < asl.FIRST_EXCLUDED
