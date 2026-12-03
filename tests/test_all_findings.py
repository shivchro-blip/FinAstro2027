"""The 2026 calendar's "All findings in one place" section (user, 29 Nov 2026): the yoga follow-ups and the five
traditional timing rules (tools/western_timing_rules.py) are loaded, summarised and dated, and nothing already over is listed.

    python -m pytest -q tests/test_all_findings.py
"""
import datetime as dt
import importlib.util
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "reports" / "calendar_2026-11-24_to_2026-12-31_ET.html"
WT = ROOT / "build" / "pdfref" / "western_timing_rules_ET.json"


def _cal():
    spec = importlib.util.spec_from_file_location("cal26_all", ROOT / "tools" / "calendar_2026.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CAL = _cal()


def test_page_has_the_section_and_links():
    h = PAGE.read_text(encoding="utf-8")
    for sid in ("all", "yf", "wt"):
        assert f"id='{sid}'" in h and f"href='#{sid}'" in h
    assert h.index("id='all'") < h.index("id='read'")
    sec = h[h.index("id='all'"):h.index("id='read'")]
    for name in ("Signal-table labels", "Solar return", "Global Predictions", "FinAstrology11 yoga claim", "Five traditional timing rules", "Nitya Yoga Research Engine"):
        assert name in sec


def test_timing_rules_record():
    w = json.loads(WT.read_text())
    assert w["family"]["tests"] >= 40 and all(x["bh_q"] > 0.05 for x in w["family"]["lowest"])
    for x in w["sky_now"]:
        assert x["rule"].startswith(("1a", "1b", "3 ")) or x["rule"] in w["markets"]["spx"][CAL.WT_PIVOT]
        assert CAL.wt_record(w, x["rule"])
    nm = [x for x in w["sky_now"] if x["kind"] == "new_moon"]
    assert any(x["at"].startswith("2026-12-08") for x in nm)


def test_wt_on_windows():
    w = {"sky_now": [dict(at="2026-11-29T16:00-05:00", end="2026-12-10T00:00-05:00", text="Mars square Uranus", rule="r"),
                     dict(at="2026-12-08T20:00-05:00", end=None, text="New Moon", rule="r")]}
    assert [x["text"] for x in CAL.wt_on(w, dt.date(2026, 12, 8))] == ["Mars square Uranus", "New Moon"]
    assert CAL.wt_on(w, dt.date(2026, 12, 11)) == []
    assert CAL.wt_on(None, dt.date(2026, 12, 8)) == []


def test_dated_items_not_over():
    """Every row in the dated-item table is on or after the page's start of 'now', and no ended window is listed."""
    h = PAGE.read_text(encoding="utf-8")
    sec = h[h.index("id='all'"):h.index("id='read'")]
    start = dt.datetime.strptime(re.search(r"Every dated item, (\d\d \w\w\w)", sec).group(1) + " 2026", "%d %b %Y").date()
    dates = [dt.date.fromisoformat(d) for d in re.findall(r"href='#d(\d{4}-\d\d-\d\d)'", sec)]
    assert dates and dates == sorted(dates) and min(dates) >= start
    assert "Mars square Sun" not in sec and "24 – 27 Nov 2026" not in sec


def test_follow_up_rows():
    yf = {k: json.loads((ROOT / "build" / "pdfref" / f"yoga_{k}_ET.json").read_text()) for k in CAL.YF_KEYS}
    rows = CAL.yf_rows(yf, json.loads((ROOT / "build" / "pdfref" / "yoga_claim_ET.json").read_text()))
    assert len(rows) == len(CAL.YF_KEYS)
    assert any("Saubhagya" in r[1] and "Next:" in r[1] for r in rows)


def test_page_layout_and_script():
    """The restyled page keeps its hero, sticky menu and back-to-top button, and each script block starts its own statement
    (a missing semicolon once made the previous line call it, which silently disabled the 'today' highlight)."""
    h = PAGE.read_text(encoding="utf-8")
    assert "class='hero'" in h and "class='links'" in h and "id='totop'" in h
    js = h[h.rindex("<script>"):]
    assert js.count("(function(){") == js.count(";(function(){") >= 3
    p27 = (ROOT / "reports" / "calendar_2027_NY_master.html").read_text(encoding="utf-8")
    assert 'class="hero"' in p27 and '<tbody id="t">' in p27 and 'id="cnt"' in p27


def test_tithi_study_and_page():
    """Tithi (tools/tithi_study.py): all 30 tithis on both markets, spans that tile the period, a sunrise tithi for every
    weekday, and its place in the 2026 calendar (section, day cards, findings row)."""
    T = json.loads((ROOT / "build" / "pdfref" / "tithi_study_ET.json").read_text())
    for mk in ("spx", "sensex"):
        rows = T["markets"][mk]["tithis"]
        assert [r["tithi"] for r in rows] == list(range(1, 31)) and all(r["all"]["n"] > 100 for r in rows)
    assert T["lowest_q"]["q"] > 0.05
    sp = T["spans"]
    assert all(a["end"] == b["start"] for a, b in zip(sp, sp[1:]))
    assert all((b["tithi"] - a["tithi"]) % 30 in (1, 2) for a, b in zip(sp, sp[1:]))     # 2 = a kshaya tithi skipped
    assert {"spx", "sensex"} <= set(T["sunrise_tithi"]["2026-12-03"])
    h = PAGE.read_text(encoding="utf-8")
    assert "id='tithi'" in h and "href='#tithi'" in h and "<b>Tithi</b>: at New York sunrise" in h
    sec = h[h.index("id='all'"):h.index("id='read'")]
    assert "Tithi (all 30" in sec


def test_tithi_at_matches_panchang():
    import sys
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("tithi_t", ROOT / "tools" / "tithi_study.py")
    ts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ts)
    from finastro import panchang
    t = dt.datetime(2026, 12, 3, 12, tzinfo=dt.timezone.utc)
    assert ts.tithi_at(t) == panchang.at(t).tithi_num
    assert ts.tname(15) == "Purnima" and ts.tname(30) == "Amavasya" and ts.tname(26) == "Krishna Ekadashi"


def test_bhadra_december():
    """Bhadra (2 Dec 2026): every December window in the calendar with its sec-142 tone, in the Panchang section, the day
    cards, the dated items and the findings table."""
    h = PAGE.read_text(encoding="utf-8")
    assert "id='bhadra'" in h and "<b>Bhadra</b>: Tue 29 Dec 02:55" in h
    sec = h[h.index("id='bhadra'"):]
    sec = sec[:sec.index("</table>")]
    assert sec.count("<tr><td class='n'>") == 8 and len(re.findall(r"class='chip dn'[^>]*>Negative<", sec)) == 1
    top = h[h.index("id='all'"):h.index("id='read'")]
    assert "Bhadra (Vishti karana)" in top and "Bhadra 02:55" in top


def test_doc_december_coverage():
    """Every December row of every 2026-document table is accounted for in the calendar (2 Dec 2026), the added vedh rows
    are checked against our ephemeris, and the day cards show D9 positions."""
    cov = json.loads((ROOT / "build" / "pdfref" / "doc_dec2026_coverage_ET.json").read_text())
    assert cov["totals"].get("missing", 0) == 0 and sum(cov["totals"].values()) >= 190
    assert cov["checks"]["compared"] >= 30 and cov["checks"]["agree"] >= cov["checks"]["compared"] - 3
    cr = [r for r in cov["rows"] if r["section"].startswith("Chandra Rahu")]
    assert len(cr) == 3 and all(r["check"]["agree"] for r in cr)
    assert all(cov["chandra_rahu"]["record"][mk]["all"]["p_value"] > 0.05 for mk in ("spx", "sensex"))
    h = PAGE.read_text(encoding="utf-8")
    assert "id='doc26all'" in h and "href='#doc26all'" in h and "<h3>2026 document, other tables</h3>" in h and "<th>D9</th>" in h


def test_december_table_regenerated():
    """The document's December events table (pp.292-293), every row regenerated by us (3 Dec 2026): none missing, only the
    document's Saturn misprint differs, and our unprinted rows are listed with a reason and reach the day cards."""
    c = json.loads((ROOT / "build" / "pdfref" / "doc_dec2026_compare_ET.json").read_text())
    s = c["summary"]
    assert s["printed"] == 30 and s["missing"] == 0 and s["same"] >= 28
    assert all(r["printed"]["event"].startswith("Saturn Vehda") for r in c["rows"] if r["status"].startswith("time differs"))
    assert all(x["reason"] for x in c["ours_only"]) and sum(x["event"] == "Bhadra" for x in c["ours_only"]) == 3
    h = PAGE.read_text(encoding="utf-8")
    assert "id='doccmp'" in h and "href='#doccmp'" in h and "not printed by the document" in h
