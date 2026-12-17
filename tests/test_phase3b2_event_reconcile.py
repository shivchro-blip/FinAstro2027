"""Phase 3B.2 B: one-to-one reconciliation of full market-event exports."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("er", ROOT / "tools" / "phase3b2_event_reconcile.py")
er = importlib.util.module_from_spec(spec)
spec.loader.exec_module(er)


def ev(rule, s, e, tone="Bullish"):
    return {"rule_id": rule, "tone": tone, "start": s, "end": e}


def test_shift_exact_and_new_fragment():
    B = [ev("r", "2020-01-01T00:00:00+00:00", "2020-01-02T00:00:00+00:00"),
         ev("r", "2020-01-05T00:00:28+00:00", "2020-01-06T00:00:00+00:00")]
    C = [ev("r", "2020-01-01T00:00:00+00:00", "2020-01-02T00:00:00+00:00"),
         ev("r", "2020-01-05T00:00:00+00:00", "2020-01-06T00:00:00+00:00"),
         ev("r", "2020-01-09T21:01:05+00:00", "2020-01-09T21:38:05+00:00")]
    r = er.reconcile(B, C)
    assert r["pairs"] == {"exact": 1, "shift": 1}
    assert r["only_cand_n"] == 1 and r["only_cand_duration"] == {"<=1h": 1}
    assert r["start_shift_hist"] == {"0": 1, "<=30s": 1}


def test_split_window_pairs_nearest_part():
    B = [ev("r", "2020-01-01T00:00:00+00:00", "2020-01-03T00:00:00+00:00")]
    C = [ev("r", "2020-01-01T00:00:00+00:00", "2020-01-02T00:00:00+00:00"),
         ev("r", "2020-01-02T00:37:00+00:00", "2020-01-03T00:00:00+00:00")]
    r = er.reconcile(B, C)
    assert r["paired"] == 1 and r["only_cand_n"] == 1 and r["only_base_n"] == 0
