from pathlib import Path
import importlib.util

path = Path(__file__).resolve().parents[1] / "tools" / "phase3b2_metal_capture_compare.py"
spec = importlib.util.spec_from_file_location("mcc", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def ev(rule, s, e, ret=1.0, outcome="WORKED", entry="2001-01-02"):
    return {"rule_id": rule, "tone": "Bullish", "start": s, "end": e, "entry_date": entry,
            "exit_date": "2001-01-09", "ret": ret, "outcome": outcome, "n_days": 5}


def test_exact_shift_and_unmatched():
    b = [ev("r", "2001-01-01T10:00:00-05:00", "2001-01-05T10:00:00-05:00"),
         ev("r", "2001-02-01T10:00:00-05:00", "2001-02-05T10:00:00-05:00"),
         ev("q", "2001-03-01T10:00:00-05:00", None)]
    c = [ev("r", "2001-01-01T10:00:00-05:00", "2001-01-05T10:00:00-05:00"),
         ev("r", "2001-02-01T09:59:40-05:00", "2001-02-05T09:59:50-05:00"),
         ev("r", "2001-02-06T10:00:00-05:00", "2001-02-06T10:30:00-05:00")]
    pairs, ob, oc = m.pair(b, c)
    assert sorted(k for *_, k in pairs) == ["exact", "shift"]
    assert ob == [2] and oc == [2]


def test_one_to_one_never_forces_far_rows():
    b = [ev("r", "2001-01-01T10:00:00-05:00", "2001-01-02T10:00:00-05:00")]
    c = [ev("r", "2001-03-01T10:00:00-05:00", "2001-03-02T10:00:00-05:00")]
    pairs, ob, oc = m.pair(b, c)
    assert pairs == [] and ob == [0] and oc == [0]


def test_financial_and_verdict_changes_reported():
    b = {"events": [ev("r", "2021-01-27T17:00:00-05:00", "2021-02-04T12:35:09-05:00", -0.53, "FAILED", "2021-01-27")],
         "rules": [{"id": "r", "n": 1, "verdict": "Mixed"}], "totals": {}}
    c = {"events": [ev("r", "2021-01-27T16:59:49-05:00", "2021-02-04T12:34:55-05:00", -0.85, "FAILED", "2021-01-26")],
         "rules": [{"id": "r", "n": 1, "verdict": "Failed"}], "totals": {}}
    r = m.compare(b, c)
    assert r["pairs"] == {"shift": 1}
    assert len(r["paired_financial_changes"]) == 1
    assert r["verdict_changes"] == {"r": ["Mixed", "Failed"]}
    assert r["start_shift_hist"] == {"<=30s": 1}


def test_nearest_root_offset():
    roots = [{"root": "2015-11-02T21:01:04.325-05:00", "body": "Venus"},
             {"root": "2015-11-02T21:38:04.944-05:00", "body": "Mars"}]
    n = m.nearest(roots, "2015-11-02T21:38:05-05:00")
    assert n["body"] == "Mars" and 0 < n["offset_s"] < 1


def test_probe_screen_one_year_has_no_omissions():
    """Candidate engine covers every flagged midpoint state of 2006 (baseline omitted 19 of 21)."""
    spec2 = importlib.util.spec_from_file_location(
        "screen", Path(__file__).resolve().parents[1] / "tools" / "phase3b2_probe_screen.py")
    s = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(s)
    r = s.screen(2006, 2007)
    assert (r["probes"], r["flagged"], r["window_predicates"]) == (227, 21, 588)
    assert r["omitted"] == 0


def test_sweep_pairing_matches_quadratic():
    import random
    random.seed(3)
    b, c = [], []
    for k in range(200):
        s = 978307200 + k * 50000 + random.randint(0, 40000)
        e = s + random.randint(600, 200000)
        iso = lambda x: __import__("datetime").datetime.fromtimestamp(x, __import__("datetime").timezone.utc).isoformat()
        r = random.choice("abc")
        b.append(ev(r, iso(s), iso(e)))
        if random.random() < 0.9:
            d = random.choice([0, 0, -11, -28, 3])
            c.append(ev(r, iso(s + d), iso(e + d)))
    p1 = m.pair(b, c)
    p2 = m.pair_sweep(b, c)
    assert sorted(p1[0]) == sorted(p2[0]) and sorted(p1[1]) == sorted(p2[1]) and sorted(p1[2]) == sorted(p2[2])
