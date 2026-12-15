"""FinAstrology11 yoga claim (tools/yoga_claim.py), an outside forecast: yoga numbering, the sunrise reading, the scoring
arithmetic, the published record (build/pdfref/yoga_claim_ET.json) and its place in the 2026 calendar.

    python -m pytest -q tests/test_yoga_claim.py
"""
import datetime as dt
import importlib.util
import json
import os
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
JS = ROOT / "build" / "pdfref" / "yoga_claim_ET.json"
REPORTS = ROOT / ("build/pdfref" if os.environ.get("FINASTRO_TEST_BUILD") == "1" else "reports")
PAGE = REPORTS / "calendar_2026-11-24_to_2026-12-31_ET.html"
PAGE_DATA = ROOT / "build" / "pdfref" / "calendar_2026-11-24_to_2026-12-31_ET.json"


def _mod():
    spec = importlib.util.spec_from_file_location("yoga_claim_t", ROOT / "tools" / "yoga_claim.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


YC = _mod()


@pytest.fixture(autouse=True)
def _frame():
    """Every test computes in the configured frame, whatever another test file left in Swiss Ephemeris' global state."""
    YC.set_frame()


@pytest.fixture(scope="module")
def j():
    return json.loads(JS.read_text())


# ------------------------------------------------------------------ definitions
def test_yoga_numbers():
    assert [YC.YN[y] for y in sorted(YC.BULL)] == ["Priti", "Saubhagya", "Shiva"]
    assert [YC.YN[y] for y in sorted(YC.BEAR)] == ["Atiganda", "Dhriti", "Vyaghata", "Siddhi", "Shukla"]
    assert YC.YN.index("Shukla") == 23 and YC.YN.index("Shula") == 8 and 8 not in YC.BEAR     # Shukla (24th) is not Shula (9th)
    assert not YC.BULL & YC.BEAR


def test_sunrise_yogas_november():
    cases = {("spx", dt.date(2026, 11, 2)): "Shukla", ("sensex", dt.date(2026, 11, 3)): "Shukla", ("spx", dt.date(2026, 11, 24)): "Shiva",
             ("sensex", dt.date(2026, 11, 25)): "Shiva", ("sensex", dt.date(2026, 11, 19)): "Vyaghata", ("spx", dt.date(2026, 11, 18)): "Vyaghata",
             ("spx", dt.date(2026, 11, 9)): "Saubhagya", ("sensex", dt.date(2026, 11, 13)): "Dhriti"}
    for (mk, d), name in cases.items():
        y = YC.session_yogas(mk, d)
        assert YC.YN[y["ys"]] == name, (mk, d)
        assert YC.direct_sunrise_yoga(mk, d) == y["ys"], (mk, d)          # independent Swiss Ephemeris recomputation


def test_readings_differ_when_the_yoga_changes_before_or_during_the_session():
    y = YC.session_yogas("sensex", dt.date(2026, 11, 19))             # Vyaghata ends 07:42 IST, before the 09:15 open
    assert (YC.YN[y["ys"]], YC.YN[y["yo"]], YC.YN[y["ym"]]) == ("Vyaghata", "Harshana", "Harshana")
    y = YC.session_yogas("sensex", dt.date(2026, 11, 2))              # Shubha to 12:06 IST, then Shukla for 3 h 24 of the 6 h 15 session
    assert (YC.YN[y["ys"]], YC.YN[y["yo"]], YC.YN[y["ym"]]) == ("Shubha", "Shubha", "Shukla")
    y = YC.session_yogas("sensex", dt.date(2026, 11, 25))             # Shiva to 11:59 IST, Siddha for the rest: most of the session is Siddha
    assert (YC.YN[y["yo"]], YC.YN[y["ym"]]) == ("Shiva", "Siddha")


def test_yoga_span_brackets_sunrise():
    y = YC.session_yogas("sensex", dt.date(2026, 11, 3))
    s, e = YC.yoga_span(y["sunrise"])
    assert s < y["sunrise"] < e
    assert e.astimezone(YC.IST).strftime("%d %H:%M") == "03 09:54"       # Shukla ends 09:54 IST on 3 Nov


# ------------------------------------------------------------------ scoring arithmetic
def test_judge_counts_and_chance():
    items = [(1, 1.0, (0.75, 0.7)), (1, -0.6, (0.75, 0.7)), (-1, -0.2, (0.75, 0.7)), (0, 2.0, (0.75, 0.7))]
    a, r = YC.judge(items, "all"), YC.judge(items, "rule")
    assert (a["n"], a["right"], a["up_calls"], a["down_calls"]) == (3, 2, 2, 1)
    assert a["chance"] == round((0.75 + 0.75 + 0.25) / 3 * 100, 1)
    assert (r["n"], r["right"], r["chance"]) == (2, 1, 70.0)            # the -0.2% move is too small to count
    assert YC.judge([], "all")["hit"] is None and YC.p_two(0, []) is None


def test_bh():
    assert YC.bh([0.01, 0.04, 0.03, 0.5]) == [0.04, 0.0533, 0.0533, 0.5]


def test_set_tallies_match_a_direct_count():
    days = [dict(d=dt.date(2010, 1, 4) + dt.timedelta(days=i), r1=r, ys=y) for i, (r, y) in enumerate(
        [(1.0, 1), (-0.7, 1), (0.3, 3), (-1.2, 23), (0.9, 23), (0.0, 19), (-0.6, 5)])]
    sh = YC.up_shares(days)
    t = YC.tallies(days, sh)
    k, n = YC.set_all(t, YC.BULL, YC.BEAR)
    direct = [((x["r1"] > 0) == (YC.call_of(x["ys"]) > 0)) for x in days if YC.call_of(x["ys"]) and x["r1"] != 0]
    assert (k, n) == (sum(direct), len(direct))
    k6, n6, mu, _ = YC.set_rule(t, YC.BULL, YC.BEAR)
    s = YC.score(days, "ys", sh)["rule"]
    assert (k6, n6) == (s["right"], s["n"]) and round(mu / n6 * 100, 1) == s["chance"]


# ------------------------------------------------------------------ the published record
def test_record_checks_pass(j):
    assert j["checks"] and all(c["ok"] for c in j["checks"]), [c for c in j["checks"] if not c["ok"]]
    assert j["claim"]["bullish"] == ["Shiva", "Saubhagya", "Priti"] and j["claim"]["accuracy"] == "65 to 74%"


def test_november_recount_and_values(j):
    days = j["november"]["days"]
    assert days[0]["date"] == "2026-11-02" and days[-1]["date"] <= "2026-11-27"
    for mk in ("spx", "sensex"):
        rows = [r[mk] for r in days if r.get(mk)]
        a, r = j["november"]["markets"][mk]["main"]["all"], j["november"]["markets"][mk]["main"]["rule"]
        called = [c for c in rows if c["result"] in ("right", "wrong")]
        assert (a["n"], a["right"]) == (len(called), sum(c["result"] == "right" for c in called))
        dec = [c for c in rows if c["result_rule"] in ("right", "wrong")]
        assert (r["n"], r["right"]) == (len(dec), sum(c["result_rule"] == "right" for c in dec))
        for c in rows:
            assert c["call"] == ("Bullish" if c["yoga"] in j["claim"]["bullish"] else "Bearish" if c["yoga"] in j["claim"]["bearish"] else "no call")
    m = j["november"]["markets"]
    assert (m["spx"]["main"]["all"]["right"], m["spx"]["main"]["all"]["n"], m["spx"]["main"]["rule"]["right"], m["spx"]["main"]["rule"]["n"]) == (4, 6, 2, 3)
    assert (m["sensex"]["main"]["all"]["right"], m["sensex"]["main"]["all"]["n"], m["sensex"]["main"]["rule"]["right"], m["sensex"]["main"]["rule"]["n"]) == (3, 6, 1, 4)


def test_long_records_at_chance(j):
    L = j["long"]
    for mk, hit in (("spx", 48.5), ("sensex", 48.9)):
        a = L[mk]["main"]["all"]
        assert abs(a["hit"] - hit) <= 1.0 and abs(a["hit"] - a["chance"]) < 3 and a["n"] > 1800
        assert all(abs(h["all"]["hit"] - h["all"]["chance"]) < 4 for h in L[mk]["halves"].values())
        assert abs(L[mk]["random_lists"]["claim_edge"]) < 3 and 20 < L[mk]["random_lists"]["as_good_pct"] < 80
        assert len(L[mk]["yogas"]) == 8 and min(y["q"] for y in L[mk]["yogas"]) > 0.5
        assert L[mk]["fit_next"]["next_at65"] == 0 and 45 < L[mk]["fit_next"]["next_pooled"] < 53 and len(L[mk]["fit_next"]["fits"]) == 25
    assert abs(L["spx_1928"]["main"]["all"]["hit"] - L["spx_1928"]["main"]["all"]["chance"]) < 2
    rec = L["sensex"]["recent"]
    assert rec["last12"]["all"]["hit"] >= 65 and rec["as_good_pct"] < 1         # the claimed figure reproduces only on the last 12 months
    assert abs(rec["before"]["all"]["hit"] - rec["before"]["all"]["chance"]) < 3


def test_all_methods_what_if(j):
    """November with every day-call method, with and without the claim: the recount equals the November review's pooled figure,
    and adding the claim adds exactly its own calls."""
    am = j["all_methods"]
    assert am.get("markets"), am
    rev = json.loads((ROOT / "build" / "pdfref" / "november_review_2026-11_ET.json").read_text())
    assert "Combined lean, every day (above / below base)" not in am["layers"]          # a lean every day, not a call: out of the pool, as in the review
    for mk in ("spx", "sensex"):
        m = am["markets"][mk]
        assert m["check"]["ok"], m["check"]
        w, wy = m["pooled"]["without"]["all"], m["pooled"]["with_yoga"]["all"]
        assert (w["right"], w["n"]) == (rev["fd_pooled"][mk]["d1_right"], rev["fd_pooled"][mk]["d1_calls"])
        y = j["november"]["markets"][mk]["main"]["all"]
        assert (wy["right"] - w["right"], wy["n"] - w["n"]) == (y["right"], y["n"])
        lay = m["model"]["layer"]
        assert sum(s["sessions"] for s in lay["states"].values()) > 6000 and isinstance(lay["kept"], bool)
        assert abs(lay["states"]["Bullish"]["shift"]) < 5 and abs(lay["states"]["Bearish"]["shift"]) < 5     # shrunk weights stay small
        for c in m["vote"]["changed"] + m["model"]["changed"]:
            assert c["before"] != c["after"]
    b = am["both"]
    assert b["pool_y"]["all"]["n"] - b["pool"]["all"]["n"] == sum(j["november"]["markets"][mk]["main"]["all"]["n"] for mk in ("spx", "sensex"))


def test_forward_record(j):
    F = j["forward"]
    assert F["start"] == "2026-11-30" and F["calls"][0]["date"] == "2026-11-30"
    last = max(j["prices_to"].values())
    for r in F["calls"]:
        for mk in ("spx", "sensex"):
            c = r.get(mk) or {}
            assert "move" not in c or r["date"] <= last
            assert c.get("closed") or c["yoga"] in YC.YN
    assert {r["date"] for r in F["calls"]}.isdisjoint({r["date"] for r in j["november"]["days"]})


def test_not_a_rule():
    for f in ("finastro/pdfref/catalogue.py", "tools/forward_daybyday.py", "tools/combined_probability.py", "tools/market_signal_table.py",
              "tools/month_outlook.py"):
        text = (ROOT / f).read_text()
        assert "FinAstrology" not in text and "yoga_claim" not in text, f


# ------------------------------------------------------------------ the 2026 calendar
def test_calendar_section_and_day_lines():
    page = PAGE.read_text(encoding="utf-8")
    data = json.loads(PAGE_DATA.read_text())
    assert "id='yoga'" in page and "href='#yoga'>Yoga claim</a>" in page
    a, b = dt.date.fromisoformat(data["start"]), dt.date.fromisoformat(data["end"])
    weekdays = sum(1 for i in range((b - a).days + 1) if (a + dt.timedelta(days=i)).weekday() < 5)
    assert page.count("<b>FinAstrology11 yoga</b> (outside forecast)") == weekdays
    chk = [c for c in data["checks"] if c["name"].startswith("FinAstrology11 yoga claim")]
    assert len(chk) == 1 and chk[0]["ok"]
    i = page.index("id='yoga'")
    sec = page[i:page.index("<h2 ", i + 10)]
    assert "November 2026, day by day" in sec and "Where “65 to 74%” comes from" in sec
    assert "November 2026: all our methods, with the yoga claim added" in sec
    assert not re.search(r"S&(?!amp;)", sec)                                                     # every ampersand escaped in the section
