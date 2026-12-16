"""Exercise the registered detector, counting policy and frozen research roots."""
import ast
import csv
import datetime as dt
import hashlib
import io
import zipfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from finastro.pdfref import catalogue, engine, user_rules
from finastro.pdfref.detect import aspects

DOC = Path(__file__).resolve().parents[1] / "docs"
B1 = next(r for r in catalogue.RULES if r.id.startswith("ta_s34b01_"))
UTC = dt.timezone.utc


def detect(start, end):
    return B1.detector(SimpleNamespace(grid=engine.Grid(start, end)))


@pytest.mark.parametrize("shift", [0, 12, 40])
def test_anuradha_contact_tail(shift):
    start = dt.datetime(2022, 12, 3, 0, shift, tzinfo=UTC)
    first, last = detect(start, start + dt.timedelta(hours=3))
    assert first.end == last.start
    assert first.facts["value"] == ("Mercury", "Jupiter", "Venus")
    assert last.facts["value"] == ("Jupiter", "Venus")
    assert last.start.astimezone(ZoneInfo("America/New_York")).isoformat() == "2022-12-02T20:17:30-05:00"
    assert last.end == dt.datetime(2022, 12, 3, 1, 21, 4, tzinfo=UTC)


@pytest.mark.parametrize("seconds", [0, 1, 5, 214])
def test_adjacent_edges_at_midnight(monkeypatch, seconds):
    t = dt.datetime(2027, 1, 1, tzinfo=UTC)
    real = engine.snapshot(dt.datetime(2022, 12, 3, 1, 19, tzinfo=UTC))

    def sky(at):
        s = engine.Snapshot(at, dict(real))
        s["Sun"] = SimpleNamespace(sign_i=7, nak="Anuradha" if at < t + dt.timedelta(seconds=seconds) else "Jyeshtha")
        s["Mercury"] = SimpleNamespace(sign_i=7 if at < t else 8)
        return s

    monkeypatch.setattr(engine, "snapshot", sky)
    rows = detect(t - dt.timedelta(minutes=23), t + dt.timedelta(minutes=37))
    assert rows[0].end == t
    assert len(rows) == 1 + bool(seconds)
    if seconds:
        assert rows[-1].start == t
        assert (rows[-1].end - t).total_seconds() == seconds
        assert rows[-1].facts["value"] == ("Jupiter", "Venus")


def test_reference_roots_and_registry():
    with zipfile.ZipFile(DOC / "FinAstro_Phase3B_Evidence.zip") as z:
        for line in z.read("evidence.sha256").decode().splitlines():
            digest, name = line.split("  ", 1)
            assert hashlib.sha256(z.read(name)).hexdigest() == digest
        assert len(list(csv.DictReader(io.StringIO(z.read("Phase3B_Forward_Registry.csv").decode())))) == 12
        rows = list(csv.DictReader(io.StringIO(z.read("Phase3B_Astronomy_Verification.csv").decode())))
    hits = []
    for year in range(2000, 2028):
        hits.extend(detect(dt.datetime(year, 11, 10, tzinfo=UTC), dt.datetime(year, 12, 10, tzinfo=UTC)))
    assert len(hits) == 41
    for row, hit in zip([x for x in rows if x["rule"] == "B1"], hits, strict=True):
        assert ast.literal_eval(row["state"]) == hit.facts["value"]
        for k in ("start", "end"):
            assert abs((dt.datetime.fromisoformat(row[k]) - getattr(hit, k)).total_seconds()) <= 30


def test_one_node_vote_with_distinct_saturn():
    t = dt.datetime(2022, 12, 3, 1, 19, tzinfo=UTC)
    s = engine.Snapshot(t, dict(engine.snapshot(t)))
    s["Ketu"] = s["Saturn"] = s["Sun"]
    s["Rahu"] = SimpleNamespace(sign_i=(s["Sun"].sign_i + 6) % 12)
    assert aspects(s, "Rahu", "Sun") and aspects(s, "Ketu", "Rahu")
    falls = [v for v in user_rules.sun_state(s)[2] if "[U4]" in v]
    assert len(falls) == 2 and "Saturn" in falls[0]
    assert "Rahu" in falls[1] and "Sun with Ketu" in falls[1]
    detail = user_rules._contacts(("Saturn", "Rahu"), False)(s)
    assert len(detail.split("; ")) == 2 and "Sun with Ketu" in detail
    s["Rahu"], s["Ketu"] = s["Ketu"], s["Rahu"]
    assert user_rules._contacts(("Rahu",), False)(s) == "Rahu conjunct (same sign)"


def test_exclusion_from_net_and_model(monkeypatch):
    import sys
    monkeypatch.syspath_prepend(str(DOC.parent / "tools"))
    import backtest_gold as bt
    import combined_probability as cp

    t = dt.datetime(2022, 12, 3, 1, 19, tzinfo=UTC)
    row = dict(rule_id="user_sun_state_net", tone="Bearish", day=None,
               start=t, end=t + dt.timedelta(minutes=1), component=True)
    assert not bt.active_between([row], t, t)
    assert bt.active_between([dict(row, component=False)], t, t)
    assert set(cp.predictive_state("gold", t.date(), {}, "mixed")) == {"table", "v1"}
    event = detect(t.replace(minute=0), t.replace(hour=2, minute=0))[-1]
    bt.configure_metal("gold")
    bt.configure(26)
    e = bt.score(dict(rule_id=B1.id, day=None, start=event.start, end=event.end, tone="Bearish"))
    assert (e["entry_date"], e["exit_date"], e["outcome"]) == ("2022-12-02", "2022-12-09", "FLAT")
    assert e["n_days"] == 5 and e["ret"] == 0.06


def test_historical_component_ledger():
    with (DOC / "phase3b_u4_deduplication_ledger.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1529
    assert sum(int(x["fall_count_before"]) for x in rows) == 1224
    assert sum(int(x["fall_count_after"]) for x in rows) == 1081
    changes = Counter()
    for x in rows:
        before, after = x["tone_before"], x["tone_after"]
        if before != after:
            changes[before, after] += 1
        for field in ("entry_date", "exit_date", "raw_pct", "end"):
            assert x[field+"_before"] == x[field+"_after"]
        if "Sun with Ketu" not in x["fall_before"]:
            assert before == after
            continue
        start, end = (dt.datetime.fromisoformat(x[k]).astimezone(UTC) for k in ("start", "end_after"))
        _, rise, fall = user_rules.sun_state(engine.snapshot(start + (end-start)/2))
        assert "; ".join(fall) == x["fall_after"]
        assert ("Bullish" if len(rise)>len(fall) else "Bearish" if len(rise)<len(fall) else "Neutral") == after
    assert changes == {("Bearish", "Neutral"): 49, ("Neutral", "Bullish"): 30}
    assert Counter(x["outcome_after"] for x in rows) == {"WORKED":508, "FAILED":417, "FLAT":195, "NOT SCORED":409}


def test_b1_historical_ledger():
    with (DOC / "phase3b_b1_boundary_ledger.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 38
    assert Counter(x["changed"] for x in rows) == {"":36, "end":1, "added":1}
    for x in rows:
        if x["changed"] == "added":
            assert x["outcome_after"] == "FLAT"
        else:
            assert x["outcome_after"] == x["outcome_before"]
            assert x["raw_pct_before"] == x["raw_pct_after"]


def test_fractional_grid_endpoint_advances(monkeypatch):
    lo = dt.datetime(2022, 12, 3, 1, 17, 29, tzinfo=UTC)
    calls = []

    def sample(t):
        assert t > lo
        calls.append(t)
        return t

    monkeypatch.setattr(engine, "snapshot", sample)
    edge = engine._refine(lambda t: t > lo, lo, lo + dt.timedelta(seconds=1.5),
                          False, dt.timedelta(seconds=1))
    assert calls == [edge] and edge == lo + dt.timedelta(seconds=1)
