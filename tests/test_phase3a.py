"""Reproduce A10 node labels, active dates and original market outcomes."""
import csv
import datetime as dt
import importlib.util
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from finastro.pdfref import a10, catalogue, user_rules
from finastro.pdfref.detect import aspects
from finastro.pdfref.engine import Grid, snapshot

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "docs/phase3a_a10.csv").open(encoding="utf-8") as stream:
    CASES = list(csv.DictReader(stream))
A10 = next(r for r in catalogue.RULES if r.id == a10.RULE)


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def times(row):
    return tuple(dt.datetime.fromisoformat(row[k]).astimezone(dt.timezone.utc) for k in ("start_ET", "end_ET"))


def test_all_a10_contacts_and_financial_results():
    bt = load("backtest_gold")
    bt.configure(26)
    changes, differences, outcomes = [], [], Counter()
    for row in CASES:
        start, end = times(row)
        sky = snapshot(start + (end - start) / 2)
        before = catalogue.aspected_by_any(sky, "Sun", catalogue.GRAHA_MAL[1:])
        assert (", ".join(before) or "none") == row["contacts_before"]
        # Exercise the registered production detector around each boundary.
        grid = Grid(start - dt.timedelta(hours=1), end + dt.timedelta(hours=2))
        hits = [h for h in A10.detector(SimpleNamespace(grid=grid)) if h.start <= sky.t < h.end]
        assert len(hits) == 1
        hit = hits[0]
        assert abs((hit.start-start).total_seconds()) <= 30
        assert abs((hit.end-end).total_seconds()) <= 30
        assert hit.facts["value"] == f"{row['star']}; malefic with/aspecting: {row['contacts_after']}"
        if row["contacts_before"] != row["contacts_after"]:
            changes.append(row["start_ET"][:10])
            assert aspects(sky, "Ketu", "Sun") and sky["Rahu"].sign_i == sky["Sun"].sign_i
        if "Ketu" in row["contacts_after"]:
            assert sky["Ketu"].sign_i == sky["Sun"].sign_i and aspects(sky, "Rahu", "Sun")
        event = bt.score(dict(start=hit.start, end=hit.end, day=None, rule_id=a10.RULE, tone="Bullish"))
        timing = a10.plan(hit.start, hit.end, bt.D)
        assert timing == event["score_timing"]
        assert timing["entry_session"] == row["entry_session"]
        assert timing["maturity_session"] == row["maturity_session"]
        assert timing["score_mode"] == row["score_mode"]
        assert len(timing["score_sessions"]) == int(row["steps"])
        assert event["ret"] == float(row["return_pct"]) and event["outcome"] == row["outcome"]
        outcomes[event["outcome"]] += 1
        legacy = "window" if (end - start).days >= 1 else "instant"
        assert legacy == row["legacy_display"]
        if legacy != timing["score_mode"]:
            differences.append(row)
    assert changes == ["2003-05-14", "2022-04-27", "2022-04-28", "2022-05-11"]
    assert len(differences) == 14
    assert outcomes == {"WORKED": 30, "FAILED": 31, "FLAT": 9}


def test_node_policy_remains_scoped():
    row = next(x for x in CASES if x["contacts_before"] != x["contacts_after"])
    start, end = times(row)
    sky = snapshot(start + (end - start) / 2)
    assert "Ketu aspects Sun" in user_rules._k_contact(("Saturn", "Ketu"), "aspect")(sky)
    assert "Rahu conjunct" in user_rules._contacts(("Rahu",), False)(sky)
    assert "Ketu (7th)" in next(r.rule for r in catalogue.RULES if r.id.startswith("user_k_s2_"))


def test_production_keeps_benefic_conjunction_veto():
    # Mercury entered Aries before it reached Bharani in the 2026 example.
    t = dt.datetime(2026, 5, 2, tzinfo=dt.timezone.utc)
    sky = snapshot(t)
    assert sky["Sun"].nak == "Bharani"
    assert sky["Mercury"].sign_i == sky["Sun"].sign_i
    assert not any(aspects(sky, b, "Sun") for b in catalogue.GRAHA_BEN)
    assert not A10.detector(SimpleNamespace(grid=Grid(t, t + dt.timedelta(hours=1))))


def test_no_speculative_maturity_or_weekend_carry():
    # Friday after the close, Monday holiday. The fifth observed close is the following Monday.
    start = dt.datetime(2026, 9, 4, 17, tzinfo=a10.ET)
    end = start + dt.timedelta(hours=7)
    dates = [dt.date(2026, 9, n) for n in [4, 8, 9, 10, 11, 14]]
    assert a10.active(start, end, start.date())
    assert not a10.active(start, end, end.date())
    assert a10.plan(start, end, dates[:-1])["maturity_session"] is None
    assert a10.plan(start, end, dates)["maturity_session"] == "2026-09-14"
    assert a10.describe(start, end, dates, dates[2])[0]["status"] == "pending"
    assert a10.plan(start, end + dt.timedelta(days=12), dates[:2])["score_mode"] == "pending"


@pytest.mark.parametrize("name", ["forward_daybyday", "day_report"])
def test_daily_cards_do_not_extend_eligibility(name, monkeypatch):
    # A real 13-hour case whose fifth close fell outside the old six-day carry.
    start, end = times(next(x for x in CASES if x["start_ET"].startswith("2021-07-19")))
    mod = load(name)
    bt = load("backtest_gold")
    e = dict(rule_id=a10.RULE, day=None, start=start, end=end, tone="Bullish", title=A10.title, refs=A10.refs)
    monkeypatch.setattr(bt, "effective_events", lambda ctx: [e] if bt.METAL == "gold" else [])
    monkeypatch.setattr(mod, "load", lambda path, key: bt if key == "bt" else SimpleNamespace(records=lambda: {}))
    d = dt.date(2021, 7, 20)
    later = d + dt.timedelta(days=1)
    if name == "day_report":
        rows = mod.active_rules(d)
        assert not mod.active_rules(later)
    else:
        days = mod.catalogue(d, later)
        rows = days[d]
        assert not days.get(later)
    assert len(rows) == 1 and rows[0]["kind"] == "window"
    assert rows[0]["score_timing"]["score_mode"] == "instant"
    assert "Outcome close: pending" in rows[0]["score_label"]
