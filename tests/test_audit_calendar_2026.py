"""Regression tests for the QA audit of the 2026 calendar (reports/calendar_2026-11-24_to_2026-12-31_ET.html).

Each test pins one fixed defect (see build/pdfref/QA_AUDIT_calendar_2026-11-24_to_2026-12-31.md) or one invariant the audit
verified on the published page. The page invariants read the built files, so they fail if the page is not rebuilt
after a change (python tools/calendar_2026.py && python tools/publish_reports.py).
"""
from __future__ import annotations

import collections
import datetime as dt
import importlib.util
import json
import os
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
REPORTS = ROOT / ("build/pdfref" if os.environ.get("FINASTRO_TEST_BUILD") == "1" else "reports")
PAGE = REPORTS / "calendar_2026-11-24_to_2026-12-31_ET.html"
DATA = ROOT / "build" / "pdfref" / "calendar_2026-11-24_to_2026-12-31_ET.json"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def cal():
    return load("cal26_audit", "tools/calendar_2026.py")


@pytest.fixture(scope="module")
def page_html():
    return PAGE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def data():
    return json.load(open(DATA))


# ---------------------------------------------------------------- F1 publishing picks the canonical page by name
def test_publish_keeps_the_full_2026_page_when_another_range_exists(tmp_path):
    pub = load("pub_audit", "tools/publish_reports.py")
    b, d = tmp_path / "b", tmp_path / "r"
    b.mkdir()
    d.mkdir()
    (b / "calendar_2026-11-24_to_2026-12-31_ET.html").write_text("FULL")
    (b / "calendar_2026-12-01_to_2026-12-31_ET.html").write_text("PARTIAL")      # an ad-hoc build of another range
    (b / "calendar_2027_NY_master.html").write_text("2027")
    pub.B, pub.DEST = b, d
    pub.main()
    assert (d / "calendar_2026-11-24_to_2026-12-31_ET.html").read_text() == "FULL"
    assert not (d / "calendar_2026-12-01_to_2026-12-31_ET.html").exists()


def test_publish_leaves_the_nitya_yoga_dashboard(tmp_path):
    """The engine's dashboard is published by nitya_yoga itself; publishing the calendars must not delete it."""
    pub = load("pub_audit3", "tools/publish_reports.py")
    b, d = tmp_path / "b", tmp_path / "r"
    b.mkdir()
    d.mkdir()
    (b / "calendar_2026-11-24_to_2026-12-31_ET.html").write_text("FULL")
    (b / "calendar_2027_NY_master.html").write_text("2027")
    (d / "nitya_yoga_dashboard.html").write_text("DASH")
    (d / "stray.html").write_text("X")
    pub.B, pub.DEST = b, d
    pub.main()
    assert (d / "nitya_yoga_dashboard.html").read_text() == "DASH"
    assert not (d / "stray.html").exists()


def test_publish_refuses_and_deletes_nothing_when_a_kept_page_is_missing(tmp_path):
    pub = load("pub_audit2", "tools/publish_reports.py")
    b, d = tmp_path / "b", tmp_path / "r"
    b.mkdir()
    d.mkdir()
    (b / "calendar_2027_NY_master.html").write_text("2027")
    (d / "calendar_2026-11-24_to_2026-12-31_ET.html").write_text("PUBLISHED")
    pub.B, pub.DEST = b, d
    with pytest.raises(SystemExit):
        pub.main()
    assert (d / "calendar_2026-11-24_to_2026-12-31_ET.html").read_text() == "PUBLISHED"


# ---------------------------------------------------------------- F2 a month is never first frozen after it begins
def _days():
    return [{"date": "2027-01-04", "prob": {"spx": {}}, "signals": {}, "v1": {"bias": "Neutral"}, "author": {"rules": [], "forecasts": []}}]


def test_freeze_is_not_created_after_the_month_has_begun(tmp_path):
    mo = load("mo_audit", "tools/month_outlook.py")
    mo.OUT = tmp_path
    r = mo.freeze(_days(), dt.datetime(2027, 1, 15, 12, tzinfo=mo.ET), "2027-01")
    assert r["missing"] and not r["rewritten"] and r["frozen_at"] is None
    assert not (tmp_path / "january_2027_calls_ET.json").exists()


def test_freeze_before_the_month_writes_and_after_it_keeps(tmp_path):
    mo = load("mo_audit2", "tools/month_outlook.py")
    mo.OUT = tmp_path
    r1 = mo.freeze(_days(), dt.datetime(2026, 12, 31, 23, tzinfo=mo.ET), "2027-01")     # the day before: written
    assert r1["rewritten"] and (tmp_path / "january_2027_calls_ET.json").exists()
    r2 = mo.freeze(_days(), dt.datetime(2027, 1, 1, 0, 5, tzinfo=mo.ET), "2027-01")     # the month has begun: kept
    assert not r2["rewritten"] and r2["frozen_at"] == r1["frozen_at"]


def test_month_update_handles_a_month_without_a_frozen_record(tmp_path):
    dr = load("dr_audit", "tools/deep_dive_render.py")
    o = json.load(open(ROOT / "build" / "pdfref" / "january_2027_outlook_ET.json"))
    o["frozen"] = dict(path="january_2027_calls_ET.json", frozen_at=None, rewritten=False, missing=True, sessions={})
    (tmp_path / "january_2027_outlook_ET.json").write_text(json.dumps(o))
    assert "no frozen record to score" in dr.month_update_html(tmp_path, "2027-01")


# ---------------------------------------------------------------- F3 grid-based change times are marked
def test_change_row_marks_grid_times_only(cal):
    c = dict(kind="exact degree aspect", text="Sun–Moon exact opposition (180°)", pos="", et="Tue 24 Nov 10:00 EST", ist="Tue 24 Nov 20:30 IST", exact=False)
    row = cal.change_row(c)
    assert "≈10:00 EST" in row and "≈20:30 IST" in row
    assert "≈" not in cal.change_row(dict(c, exact=True))


def test_page_marks_every_grid_time_and_no_other(page_html, data):
    grid = sum(1 for x in data["days"] for c in x["changes"] if c.get("exact") is False)
    rows = re.findall(r"<tr><td class='n'>(≈?)\d\d:\d\d (?:EST|EDT)</td><td class='s'>(≈?)\d\d:\d\d IST</td>", page_html)
    assert len(rows) == sum(len(x["changes"]) for x in data["days"])
    assert sum(1 for a, b in rows if a and b) == grid > 0
    assert all(bool(a) == bool(b) for a, b in rows)
    assert page_html.count(cal_note()) == sum(1 for x in data["days"] if any(c.get("exact") is False for c in x["changes"]))


def cal_note():
    return "≈ = found on a 10-minute grid"


# ---------------------------------------------------------------- F4 the rule-record check tests something
def test_rule_record_check_counts_the_rendered_labels(cal):
    days = [dict(rules=[dict(record={"spx": None, "sensex": None}), dict(record={"spx": {"text": "x", "status": "Supported"}})])]
    ok = cal.rule_record_check(days, "<td class='s'>no scored record</td>")
    bad = cal.rule_record_check(days, "")
    assert ok["ok"] and not bad["ok"]


def test_published_rule_record_check_passes(page_html, data):
    norec = sum(1 for x in data["days"] for r in x["rules"] if not any(r["record"].values()))
    assert page_html.count("<td class='s'>no scored record</td>") == norec
    chk = [c for c in data["checks"] if c["name"].startswith("Every active rule shown")]
    assert chk and chk[0]["ok"] and "labelled so on the page" in chk[0]["detail"]


# ---------------------------------------------------------------- F6 the header states the prices the page uses
def test_price_note(cal):
    last = dict(spx=dt.date(2026, 11, 27), sensex=dt.date(2026, 11, 26), gold=dt.date(2026, 11, 27), silver=dt.date(2026, 11, 27))
    txt = cal.price_note(dt.date(2026, 11, 23), last)
    assert "model fitted to the 23 Nov 2026 close" in txt and "prices to the 27 Nov 2026 close" in txt and "Sensex 26 Nov" in txt


def test_published_header_matches_the_price_files(cal, page_html):
    last = cal.prices_to()
    top = max(last.values())
    assert f"prices to the {top.day} {top:%b %Y} close" in page_html
    assert "from prices to the 23 Nov 2026 close" not in page_html


# ---------------------------------------------------------------- F7 an unusual URL fragment cannot stop the page script
def test_page_script_reads_the_fragment_safely(cal, page_html):
    for js in (cal.JS, page_html):
        assert "querySelector(location.hash)" not in js
        assert "function byHash(h){try{return document.getElementById(decodeURIComponent(" in js


# ---------------------------------------------------------------- F8 the date range is validated before the build
def test_parse_range(cal):
    assert cal.parse_range(["calendar_2026.py"]) == (dt.date(2026, 11, 24), dt.date(2026, 12, 31))
    for bad in (["x", "2026-12-31", "2026-11-24"], ["x", "2027-03-01", "2027-03-05"], ["x", "2026-13-01"]):
        with pytest.raises(SystemExit):
            cal.parse_range(bad)


# ---------------------------------------------------------------- F9 the holiday check's detail comes from the data
def test_holiday_detail_from_the_days(cal, data):
    assert cal.holiday_detail(data["days"]) == "US: 26 Nov, 25 Dec closed; Sensex: 24 Nov, 25 Dec closed; early US closes 27 Nov, 24 Dec"
    december = [x for x in data["days"] if x["date"] >= "2026-12-01"]
    assert cal.holiday_detail(december) == "US: 25 Dec closed; Sensex: 25 Dec closed; early US closes 24 Dec"


# ---------------------------------------------------------------- F10 IST times near the year end get the right year
def test_parse_ours_year_boundary(cal):
    assert cal._parse_ours({"ist": "01 Jan 09:30"}, dt.date(2026, 12, 31)).date() == dt.date(2027, 1, 1)
    assert cal._parse_ours({"ist": "13 Dec 05:01"}, dt.date(2026, 12, 10)).date() == dt.date(2026, 12, 13)
    assert cal._parse_ours({"ist": "31 Dec 23:00"}, dt.date(2027, 1, 1)).date() == dt.date(2026, 12, 31)


# ---------------------------------------------------------------- F11 the naming scan matches the word, not a substring
def test_naming_scan_is_word_based(cal):
    assert cal.scan_text("<p>an authority on the market</p>")["author"]
    assert not cal.scan_text("<p>the author says</p>")["author"]
    assert cal.scan_text("<p>author_forecasts_ET.json</p>")["author"]


# ---------------------------------------------------------------- F12 price downloads
def _yahoo(ts_list, closes):
    return {"timestamp": ts_list, "indicators": {"quote": [{"open": closes, "high": closes, "low": closes, "close": closes}]}}


def test_fetch_leaves_out_an_intraday_bar_and_null_closes():
    fp = load("fp_audit", "tools/fetch_prices.py")
    ny = fp.NY
    t = [int(dt.datetime(2026, 11, d, 9, 30, tzinfo=ny).timestamp()) for d in (24, 25, 27)]
    during = dt.datetime(2026, 11, 27, 11, 0, tzinfo=ny)
    after = dt.datetime(2026, 11, 27, 17, 0, tzinfo=ny)
    rows = fp.rows_from(_yahoo(t, [1.0, None, 3.0]), ny, fp.FINAL["America/New_York"], during)
    assert [r[0] for r in rows] == ["2026-11-24"]                      # 25 Nov has no close, 27 Nov is still trading
    rows = fp.rows_from(_yahoo(t, [1.0, None, 3.0]), ny, fp.FINAL["America/New_York"], after)
    assert [r[0] for r in rows] == ["2026-11-24", "2026-11-27"]
    with pytest.raises(ValueError):
        fp.rows_from(_yahoo([t[0], t[0]], [1.0, 2.0]), ny)


def test_fetch_write_refuses_to_shorten_a_history(tmp_path, monkeypatch):
    fp = load("fp_audit2", "tools/fetch_prices.py")
    p = tmp_path / "x_daily_2000.csv"
    long_rows = [((dt.date(2000, 1, 3) + dt.timedelta(days=i)).isoformat(), 1, 1, 1, 1.0) for i in range(400)]
    fp.write(p, long_rows)
    short = long_rows[-30:]
    monkeypatch.delenv("FORCE", raising=False)
    with pytest.raises(SystemExit):
        fp.write(p, short)
    assert len(p.read_text().splitlines()) == 401                      # untouched
    monkeypatch.setenv("FORCE", "1")
    fp.write(p, short)
    assert len(p.read_text().splitlines()) == 31
    assert not list(tmp_path.glob("*.tmp"))


# ---------------------------------------------------------------- page invariants the audit verified
def test_every_ist_time_is_et_plus_10h30(page_html):
    pairs = re.findall(r"<td class='n'>≈?(\d\d):(\d\d) (EST|EDT)</td><td class='s'>≈?(\d\d):(\d\d) IST</td>", page_html)
    assert pairs
    for h, m, z, h2, m2 in pairs:
        off = ((int(h2) * 60 + int(m2)) - (int(h) * 60 + int(m))) % 1440
        assert off == (630 if z == "EST" else 570)


def test_ids_unique_and_internal_links_resolve(page_html):
    ids = re.findall(r"\bid=[\"']([^\"']+)[\"']", page_html)
    dup = [k for k, v in collections.Counter(ids).items() if v > 1]
    assert not dup
    links = set(re.findall(r"href=[\"']#([^\"']+)[\"']", page_html))
    assert links and links <= set(ids)
    other = REPORTS / "calendar_2027_NY_master.html"
    ids27 = set(re.findall(r"\bid=[\"']([^\"']+)[\"']", other.read_text(encoding="utf-8")))
    assert set(re.findall(r"href=[\"']calendar_2027_NY_master\.html#([^\"']+)[\"']", page_html)) <= ids27


def test_days_markets_and_checks(data):
    days = data["days"]
    assert [x["date"] for x in days] == [str(dt.date(2026, 11, 24) + dt.timedelta(days=i)) for i in range(38)]
    for x in days:
        d = dt.date.fromisoformat(x["date"])
        for mk in ("spx", "sensex", "gold", "silver"):
            assert (mk in x["prob"]) == (d.weekday() < 5 and mk not in x["closed"])
        for pr in x["prob"].values():
            assert all(0 < pr["all"][k] < 100 for k in ("up1", "up5", "big"))
    assert all(c["ok"] for c in data["checks"]) and len(data["checks"]) >= 31


def test_holidays_match_the_price_files(data):
    import csv
    files = dict(spx="spx_GSPC_daily_2000.csv", sensex="sensex_BSESN_daily_2000.csv", gold="gold_GC_F_daily_2000.csv", silver="silver_SI_F_daily_2000.csv")
    bars = {mk: {r["date"] for r in csv.DictReader(open(ROOT / "build" / "pdfref" / "backtest" / f))} for mk, f in files.items()}
    last = {mk: max(v) for mk, v in bars.items()}
    for x in data["days"]:
        for mk, why in x["closed"].items():
            if x["date"] <= last[mk]:
                assert x["date"] not in bars[mk], f"{mk} has a bar on {x['date']} ({why})"


def test_page_is_published_copy_of_the_build(page_html):
    assert page_html == (ROOT / "build" / "pdfref" / "calendar_2026-11-24_to_2026-12-31_ET.html").read_text(encoding="utf-8")


def test_no_unsafe_calls_or_secrets():
    src = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "tools").glob("*.py"))
    assert not re.search(r"\beval\(|\bexec\(|pickle\.load|yaml\.load\((?![^)]*SafeLoader)|shell=True|os\.system\(", src)
    assert not re.search(r"ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (RSA |EC )?PRIVATE KEY", src)
