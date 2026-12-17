"""Regression tests for the QA audit of the 2027 calendar (reports/calendar_2027_NY_master.html and .ics).

Each test pins one fixed defect (build/pdfref/QA_AUDIT_calendar_2027_NY_master.md) or one invariant the audit verified
by recomputation. Page and data invariants read the built files, so they fail if a change is not rebuilt
(python tools/build_pdf_calendar.py --html-only --ics-only && python tools/publish_reports.py).
"""
from __future__ import annotations

import calendar
import collections
import datetime as dt
import glob
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import re
import sys
from zoneinfo import ZoneInfo

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "pdfref"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
NY, IST = ZoneInfo("America/New_York"), ZoneInfo("Asia/Kolkata")
REPORTS = ROOT / ("build/pdfref" if os.environ.get("FINASTRO_TEST_BUILD") == "1" else "reports")
PAGE = REPORTS / "calendar_2027_NY_master.html"
ICS = REPORTS / "calendar_2027_NY_master.ics"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def page():
    return PAGE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def master():
    return json.load(open(OUT / "calendar_2027_NY_master.json", encoding="utf-8"))


@pytest.fixture(scope="module")
def ics_events():
    text = ICS.read_bytes().decode("utf-8").replace("\r\n ", "")
    return re.findall(r"BEGIN:VEVENT\r\n(.*?)END:VEVENT", text, re.S)


@pytest.fixture(scope="module")
def deep_dives():
    return [json.load(open(f)) for f in sorted(glob.glob(str(OUT / "deep_dive_2027-*_ET.json")))]


def bh(ps):
    n = len(ps)
    order = sorted(range(n), key=lambda i: ps[i])
    q, prev = [1.0] * n, 1.0
    for rank, i in reversed(list(enumerate(order, 1))):
        prev = min(prev, ps[i] * n / rank)
        q[i] = prev
    return q


# ---------------------------------------------------------------- K: Paap Kartari windows (merge across yearly files)
def test_merge_keeps_continuations_and_pair_changes():
    kt = load("kt_audit27", "tools/kartari_test.py")
    t = lambda d: dt.datetime(2027, 1, d, tzinfo=dt.timezone.utc)  # noqa: E731
    spans = [(t(1), t(10), ("Ketu", "Mars")),          # file A, cut at its edge on day 10
             (t(5), t(20), ("Ketu", "Mars")),          # file B: the same window, from its own start to its real end
             (t(20), t(25), ("Sun", "Mars")),          # a different pair starting where the first ends
             (t(21), t(24), ("Sun", "Mars"))]          # the same window seen again inside the previous one
    assert kt.merge_spans(spans) == [(t(1), t(20), ("Ketu", "Mars")), (t(20), t(25), ("Sun", "Mars"))]


def test_published_kartari_windows_include_the_missing_ones():
    kt = {r["key"]: r for r in json.load(open(OUT / "kartari_test_ET.json"))["rules"]}
    b117 = [(u["frm_iso"][:10], u["to_iso"][:10], u["pair"]) for u in kt["b117"]["upcoming"]]
    b116 = [(u["frm_iso"][:10], u["to_iso"][:10], u["pair"]) for u in kt["b116"]["upcoming"]]
    assert ("2026-11-16", "2027-03-01", "Ketu | Mars") in b117           # was cut at 31 Jan, the 2026 file's edge
    assert ("2027-08-03", "2027-08-11", "Sun | Mars") in b117           # was dropped: starts where another pair ends
    for w in (("2027-01-15", "2027-01-25", "Pluto | Rahu"), ("2027-04-28", "2027-05-11", "Sun | Uranus"), ("2027-05-27", "2027-06-23", "Sun | Ketu")):
        assert w in b116
    assert kt["b116"]["n"] == 308 and kt["b117"]["n"] == 52


def test_kartari_windows_never_overlap():
    for r in json.load(open(OUT / "kartari_test_ET.json"))["rules"]:
        ws = [(dt.datetime.fromisoformat(u["frm_iso"]), dt.datetime.fromisoformat(u["to_iso"])) for u in r["upcoming"]]
        assert all(b0 <= a1 for (_, b0), (a1, _) in zip(ws, ws[1:])), r["key"]


def test_day_notes_follow_the_corrected_windows(deep_dives):
    notes = {d["date"]: d["notes"] for dd in deep_dives for d in dd["days"]}
    assert any("Jupiter in Paap Kartari" in n for n in notes["2027-02-15"])          # inside 16 Nov - 1 Mar
    assert any("Mercury in Paap Kartari (Sun | Ketu)" in n for n in notes["2027-06-01"])
    assert not any("19/40" in n for ns in notes.values() for n in ns)                 # the old, truncated B117 record


# ---------------------------------------------------------------- I: the .ics export
@pytest.fixture(scope="module")
def calendar_pins(master):
    # The published snapshot predates the eleven karaka rules. A refresh must include them.
    rows = [{r for r in event["rule_ids"] if r.startswith("user_k_")} for event in master["events"]]
    if not any(rows) and REPORTS != OUT:
        return 2211, 11, "a329c1c2df9204486ad904358c202b13"
    assert sum(map(bool, rows)) == 86
    assert len(set().union(*rows)) == 11
    # Phase 3B replaced one duplicate U4 description (2,295 events, table e5bd201c...).
    # Phase 3B.2 corrected boundaries (user approval, 17 Dec 2026): three new D9
    # fragments on independent roots and 1,337 shifted rows, reconciled one-to-one in
    # docs/phase3b2_calendar_reconciliation_master.json.
    return 2298, 12, "799e8b673a9fe36d14669a20a6b6399c"


def test_ics_uids_are_unique_and_every_event_is_there(ics_events, master, calendar_pins):
    uids = [re.search(r"^UID:(.*)$", e, re.M).group(1) for e in ics_events]
    assert len(uids) == len(master["events"]) == calendar_pins[0]
    assert len(set(uids)) == len(uids)


def test_ics_keeps_the_times_of_existing_calendar_rows(ics_events):
    allday = sum("DTSTART;VALUE=DATE" in e for e in ics_events)
    assert allday == 101                                                             # 90 day events + 11 civil-date events
    e = next(x for x in ics_events if "UID:0e7c16b1ab771e74@" in x)                  # an existing row: one IST civil day
    assert "DTSTART:20270117T183000Z" in e and "DTEND:20270118T183000Z" in e


def test_ics_categories_are_separate_values(ics_events):
    for e in ics_events:
        cats = re.search(r"^CATEGORIES:(.*)$", e, re.M).group(1)
        for value in re.split(r"(?<!\\),", cats):
            assert value and not value.startswith(("gold\\,", "general\\,", "silver\\,"))


def test_ics_marks_windows_clipped_by_the_scan(ics_events, calendar_pins):
    text = "\n".join(ics_events)
    assert text.count("In force before the scan began") == calendar_pins[1] and text.count("Continues after the scan ends") == 7


def test_ics_format():
    raw = ICS.read_bytes()
    assert raw.count(b"\r\n") == raw.count(b"\n") and raw.endswith(b"\r\n")
    assert max(len(line) for line in raw.split(b"\r\n")) <= 75
    assert raw.startswith(b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\n") and raw.rstrip().endswith(b"END:VCALENDAR")


def test_ny_to_utc_and_unique_uids():
    bpc = load("bpc_audit27", "tools/build_pdf_calendar.py")
    assert bpc.ny_to_utc("2027-01-24 15:01 EST") == dt.datetime(2027, 1, 24, 20, 1, tzinfo=dt.timezone.utc)
    assert bpc.ny_to_utc("2027-07-04 12:00 EDT") == dt.datetime(2027, 7, 4, 16, 0, tzinfo=dt.timezone.utc)
    assert bpc.ny_to_utc("2027-01-18 (IST civil date)") is None
    assert bpc.unique_uids([dict(uid="a"), dict(uid="b"), dict(uid="a"), dict(uid="a")]) == ["a", "b", "a-2", "a-3"]


# ---------------------------------------------------------------- M: main table
def test_main_table_marks_windows_clipped_by_the_scan(page, master):
    rows = re.findall(r"<tr class=.*?</tr>", re.search(r'<tbody id="t">(.*?)</tbody>', page, re.S).group(1), re.S)
    assert len(rows) == len(master["events"])
    for e, r in zip(master["events"], rows):
        when = re.search(r"<td class='when'>(.*?)</td>", r).group(1)
        assert when.startswith("before ") == bool(e["date_time"].get("began_before_scan"))
        assert ("&rarr; after " in when) == bool(e["date_time"].get("continues_after_scan"))


def test_main_table_rows_are_pinned(page, calendar_pins):
    body = re.search(r'<tbody id="t">(.*?)</tbody>', page, re.S).group(1)
    assert hashlib.md5(body.encode()).hexdigest() == calendar_pins[2]
    if calendar_pins[0] != 2211:
        single = "Rahu aspects (7th from Rahu) (Sun with Ketu)"
        old = "Rahu aspects (7th from Rahu); Rahu aspects via 7th (Sun with Ketu)"
        assert body.count(single) == 1 and old not in body
    if calendar_pins[0] == 2295:
        # Reconstruct the Phase 3A table to reject unrelated changes.
        assert hashlib.md5(body.replace(single, old).encode()).hexdigest() == "c8d24b045504bac7c4d9ae585348bf7d"


def test_filter_controls_are_labelled(page):
    for c in ('id="q" aria-label=', 'id="src" aria-label=', 'id="mk" aria-label='):
        assert c in page


# ---------------------------------------------------------------- D: deep-dive day tables
def test_event_when_marks_grid_times_and_civil_dates():
    dr = load("dr_audit27", "tools/deep_dive_render.py")
    grid = dict(kind="exact degree aspect", et="00:00 EST", ist="10:30 IST", utc="2027-01-18T05:00:00+00:00")
    civil = dict(kind="combustion", et="13:30 EST", ist="00:00 IST", utc="2027-01-17T18:30:00+00:00")
    exact = dict(kind="sign change", et="05:36 EST", ist="16:06 IST", utc="2027-01-31T10:36:00+00:00")
    assert dr.event_when(grid) == "≈00:00 EST<br>≈10:30 IST"
    assert dr.event_when(civil) == "18 Jan (IST civil date)"
    assert "≈" not in dr.event_when(exact)


def test_page_marks_every_grid_event(page, deep_dives):
    grid = sum(1 for dd in deep_dives for d in dd["days"] for e in d["events"] if e["kind"] == "exact degree aspect")
    assert page.count("<td class='s'>≈") == grid > 1000


def test_deep_dive_event_times_dst_and_days(deep_dives):
    for dd in deep_dives:
        for d in dd["days"]:
            for e in d["events"]:
                t = dt.datetime.fromisoformat(e["utc"])
                x = t.astimezone(NY)
                assert e["et"] == f"{x:%H:%M} {x.tzname()}" and e["ist"] == f"{t.astimezone(IST):%H:%M} IST"
                assert str(x.date()) == d["date"]


# ---------------------------------------------------------------- recomputed statistics and gradings
def test_deep_dive_corrections_recompute(deep_dives):
    mk4 = ("spx", "sensex", "gold", "silver")
    for dd in deep_dives:
        cells = [(c, m, h) for c in dd["classes"].values() for m in mk4 for h in ("h1", "h5") if c["stats"][m][h]["p2"] is not None]
        assert len(cells) == dd["n_cells"]
        for (c, m, h), q in zip(cells, bh([c["stats"][m][h]["p2"] for c, m, h in cells])):
            assert abs(round(q, 4) - c["stats"][m][h]["q"]) < 1e-9
        assert {(c["label"], m, h) for c, m, h in cells if c["stats"][m][h]["p2"] < 0.05} == {(x["label"], x["market"], x["horizon"]) for x in dd["nominal"]}
        for c in dd["classes"].values():
            for m in mk4:
                b = c["stats"][m]["big"]
                if b["n"]:
                    lg, n = math.lgamma, b["n"]
                    p = sum(math.exp(lg(n + 1) - lg(i + 1) - lg(n - i + 1) + i * math.log(0.1) + (n - i) * math.log(0.9)) for i in range(b["big"], n + 1))
                    assert abs(min(1.0, p) - b["p"]) < 2e-4


def test_frozen_sessions_match_the_2027_holidays():
    us = {dt.date(2027, 1, 1), dt.date(2027, 1, 18), dt.date(2027, 2, 15), dt.date(2027, 3, 26), dt.date(2027, 5, 31), dt.date(2027, 6, 18),
          dt.date(2027, 7, 5), dt.date(2027, 9, 6), dt.date(2027, 11, 25), dt.date(2027, 12, 24)}
    bse = {dt.date(2027, 1, 26), dt.date(2027, 3, 26), dt.date(2027, 4, 14)}
    for m in range(1, 13):
        j = json.load(open(OUT / f"{calendar.month_name[m].lower()}_2027_calls_ET.json"))
        wk = [dt.date(2027, m, d) for d in range(1, calendar.monthrange(2027, m)[1] + 1) if dt.date(2027, m, d).weekday() < 5]
        assert j["sessions"]["spx"] == j["sessions"]["gold"] == j["sessions"]["silver"] == sum(d not in us for d in wk)
        assert j["sessions"]["sensex"] == sum(d not in bse for d in wk)


def test_outlook_levels_follow_their_evidence():
    for m in range(1, 13):
        o = json.load(open(OUT / f"{calendar.month_name[m].lower()}_2027_outlook_ET.json"))
        for mk, v in o["verdicts"].items():
            want = set()
            if mk in ("spx", "sensex"):
                seen = {r["title"]: r for s in o["markets"][mk]["spans"] for r in s["rules"]}
                want |= {"… " + t for t, r in seen.items() if r["picked_2000_2013"] and r["after_2013"] and r["after_2013"]["verdict"] == "held after 2013"}
                if any(c["direction"]["hit"] > c["direction"]["base"] and c["direction"]["p"] < 0.05 for c in o["kartari"]["b116"]["markets"][mk]["cases"]):
                    want.add("Mercury in Paap Kartari (B116, 2026 document)")
            if mk == "spx":
                cl = o["solar_return"].get("claims", {})
                want |= {"… Solar return rule: " + r["rule"].split(" – ")[0] for r in o["solar_return"]["rules"] if cl.get(r["rule"], {}).get("ok") and r.get("record")}
            if o["markets"][mk]["big"]["clean_active"]:
                want.add("Big days")
            assert {i["topic"] for i in v["items"] if i["level"] in ("some", "edge")} == want, (m, mk)
        assert "Sensex and Sensex" not in o["headline"] and "S&P and S&P" not in o["headline"]


def test_ids_and_links_resolve(page):
    ids = re.findall(r"\bid=[\"']([^\"']+)[\"']", page)
    assert len(ids) == len(set(ids))
    assert set(re.findall(r"href=[\"']#([^\"']+)[\"']", page)) <= set(ids)
    assert not re.findall(r"(?:src|href)=[\"']https?://", page)


def test_master_json_times_agree_across_zones(master):
    for e in master["events"]:
        d = e["date_time"]
        for side in ("start", "end"):
            u = d.get(f"{side}_UTC")
            if not u or "(IST civil date)" in (d.get(f"{side}_NY") or ""):
                continue
            t = dt.datetime.fromisoformat(u)
            x = t.astimezone(NY)
            assert d[f"{side}_NY"] == f"{x:%Y-%m-%d %H:%M} {x.tzname()}"
            assert d[f"{side}_IST"] == f"{t.astimezone(IST):%Y-%m-%d %H:%M} IST"


def test_published_copies_equal_the_builds(page):
    assert page == (OUT / "calendar_2027_NY_master.html").read_text(encoding="utf-8")
    assert ICS.read_bytes() == (OUT / "calendar_2027_NY_master.ics").read_bytes()
    assert collections.Counter(re.findall(r"<section class='dd27' id='(dd2027\d*)'", page)) == collections.Counter(
        ["dd2027"] + [f"dd2027{m:02d}" for m in range(2, 13)])
