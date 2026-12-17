"""Phase 3B.2 H/I: the output-tree comparator separates volatile stamps from content."""
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("oc", ROOT / "tools" / "phase3b2_output_compare.py")
oc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oc)


def _calls(sig, frozen):
    return {"frozen_at": frozen, "month": "2027-01", "sessions": {"gold": 1},
            "days": [{"date": "2027-01-04", "signals": {"Gold": [{"sig": sig, "st": "Moderate", "why": "x"}]}}]}


def test_frozen_stamp_is_volatile_but_signal_is_content():
    a, b = _calls("Bullish", "2026-12-01T00:00"), _calls("Bullish", "2026-12-17T00:00")
    assert oc.normal("x_calls_ET.json", json.dumps(a).encode()) == oc.normal("x_calls_ET.json", json.dumps(b).encode())
    d = oc.calls_diff(a, _calls("Bearish", "2026-12-01T00:00"))
    assert d["signal_changes"] == 1 and d["rows"][0]["market"] == "Gold"
    assert oc.calls_diff(a, b)["signal_changes"] == 0


def test_text_generation_clock_is_volatile():
    x = b"DTSTAMP:20261201T000000Z\nSUMMARY:Gold\n"
    y = b"DTSTAMP:20261217T120000Z\nSUMMARY:Gold\n"
    assert oc.normal("a.ics", x) == oc.normal("a.ics", y)
    assert oc.normal("a.ics", x) != oc.normal("a.ics", y.replace(b"Gold", b"Silver"))
