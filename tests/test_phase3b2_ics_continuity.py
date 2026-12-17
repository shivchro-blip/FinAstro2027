from pathlib import Path
import importlib.util

path = Path(__file__).resolve().parents[1] / "tools" / "phase3b2_ics_continuity.py"
spec = importlib.util.spec_from_file_location("icsc", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

ICS = ("BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:fast-gold-2027-01-22-123@finastro2027\r\nDTSTART;VALUE=DATE:20270122\r\n"
       "SUMMARY:Gold watch day (either): Moon opposite Sun\\, Moon with Ketu\r\n"
       "DESCRIPTION:Window 2027-01-21 to 2027-01-27: Big-move watch: Jupiter changes sign\\; full moon. Fast trig\r\n"
       " gers tested inside windows 2000-2026\\; none passes FDR.\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")


def test_parse_unfolds_and_recovers_item(tmp_path):
    p = tmp_path / "a.ics"
    p.write_text(ICS, encoding="utf-8")
    (e,) = m.parse(p)
    assert e["DTSTART"] == "20270122"
    assert e["item"] == "Big-move watch: Jupiter changes sign; full moon"
    assert e["window"] == ["2027-01-21", "2027-01-27"]


def test_legacy_identifier_is_process_dependent_and_candidate_is_not():
    items = ["Big-move watch: full moon", "Single lead: Jupiter changes sign"]
    a, b = (m.run_seed(m.LEGACY, items, s) for s in (1, 137))
    assert a != b
    c, d = (m.run_seed(m.CANDIDATE, items, s) for s in (1, 137))
    assert c == d and all(len(x) == 20 for x in c)
