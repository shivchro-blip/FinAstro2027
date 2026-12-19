"""The final 2026 calendar: one page, 24 Nov - 31 Dec 2026, built fresh from every layer we have.

    python tools/calendar_2026.py [START] [END]          # default 2026-11-24 to 2026-12-31 (US Eastern dates)

Content, rebuilt on each run (nothing copied from older pages):
  * the sky for every day (tools/forward_daybyday.build: positions, panchang, every change with ET and IST times);
  * the four markets (S&P 500, BSE Sensex, gold, silver): signal-table label and its reasons, combined probabilities
    (up that day, up over 5 sessions, big day; tools/combined_probability.py), supported catalogue rules, calendar-layer
    verdicts, big-move watch and robust volatility factors, Model v1.0 (gold);
  * Solar return: the month's chart reading and the daily call generated the Solar return way
    (tools/solar_return_generate.py), Solar return's own forecasts that cover the day, its transit rules and their records;
  * every catalogue rule and calendar row active, with its 26-year record; outlook, agreement and fast-trigger items;
    classical gochara / Chandra bala / Tara bala (user request, flagged); the Mars-Jupiter-node lead;
  * a track record (13-year walk-forward, last 60 days, 1-23 Nov) and why the Sensex scored higher than the S&P;
  * automatic verification checks, printed at the bottom of the page.
Dashas are parked (user, 24 Nov 2026) and do not appear. Market prices and astrology only.
Writes build/pdfref/calendar_2026-11-24_to_2026-12-31_ET.{html,json}.
"""
from __future__ import annotations

import collections
import datetime as dt
import html
import json
import pathlib
import re
import sys
from zoneinfo import ZoneInfo

import swisseph as swe

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "pdfref"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from finastro import ephem as EPHE  # noqa: E402
from model_check_60d import load, table_rows  # noqa: E402
from finastro.panchang import YOGA_NAMES, tithi_name  # noqa: E402

ET = ZoneInfo("America/New_York")
IST_TZ = ZoneInfo("Asia/Kolkata")
MKS = ("spx", "sensex", "gold", "silver")
NAME = {"spx": "S&P 500", "sensex": "BSE Sensex", "gold": "Gold", "silver": "Silver"}
SHORT = {"spx": "S&P", "sensex": "Sensex", "gold": "Gold", "silver": "Silver"}
GOOD = ("Strongest", "Supported", "Consistent")
MAJOR = ("sign change", "station", "lunation", "eclipse", "combustion", "exact aspect")
SLOW = ("Jupiter", "Saturn", "Rahu", "Ketu", "Uranus", "Neptune", "Pluto")
E = html.escape


# ------------------------------------------------------------------ tuning from the November 2026 review (tools/november_review.py)
TUNE = dict(low_grey=False, model_colour=True, big_ok=set(MKS), watch_note="", vol_clean=False, vol_ok={})


def set_tuning(nov):
    """Apply the review's changes: Low labels grey, model probabilities uncoloured, big-day chance counted only where it held up."""
    if not nov:
        return
    rec = {r["id"]: r for r in nov.get("recommendations", [])}
    if rec.get("labels", {}).get("applied"):
        TUNE["low_grey"] = True
    if rec.get("model", {}).get("applied"):
        TUNE["model_colour"] = False
    if rec.get("big_days", {}).get("applied"):
        TUNE["big_ok"] = set(rec["big_days"].get("keep", []))
        if rec["big_days"].get("vol_ok") is not None and (OUT / "bigday_clean_test_ET.json").exists():
            TUNE["vol_clean"], TUNE["vol_ok"] = True, rec["big_days"]["vol_ok"]
    if rec.get("watch_windows", {}).get("applied"):
        TUNE["watch_note"] = " (no proven lift)"


def vol_status(mk, text):
    """Big-day factor status from the clean test: passes, or was chosen with data it is scored on."""
    if not TUNE["vol_clean"]:
        return ""
    return "passes a clean test" if any(k in text for k in TUNE["vol_ok"].get(mk, [])) else "in sample only"


def _why(sig):
    return sig.get("why") if isinstance(sig.get("why"), str) else "; ".join(sig.get("why") or [])


def lab_cls(sig, mk=None):
    if sig.get("sig") == "Volatile" and TUNE["vol_clean"] and mk:
        return "vo" if vol_status(mk, _why(sig)) == "passes a clean test" else "nt"
    return "nt" if TUNE["low_grey"] and sig.get("st") == "Low" else tone(sig["sig"])


def lab_title(sig, mk=None):
    w = _why(sig)
    if TUNE["low_grey"] and sig.get("st") == "Low":
        w += " | Low: a lean, not a day call (November 2026 review)"
    if sig.get("sig") == "Volatile" and TUNE["vol_clean"] and mk:
        w += f" | big-day factor: {vol_status(mk, w)}"
    return w


def model_cls(v, b):
    if not TUNE["model_colour"]:
        return ""
    return "t-up" if v >= b + 2 else "t-dn" if v <= b - 2 else ""


# ------------------------------------------------------------------ data
def prices_to():
    """Date of the last close in each market's price file (tools/model_check_60d.PRICE): the scored results use them."""
    import csv
    from model_check_60d import PRICE
    out = {}
    for mk, f in PRICE.items():
        with open(OUT / "backtest" / f, newline="") as fh:
            last = None
            for r in csv.DictReader(fh):
                last = r["date"]
        out[mk] = dt.date.fromisoformat(last)
    return out


def price_note(fit_end, last):
    """The header's data statement: the model's fit end and the last close the scored results use, per market when they differ."""
    if not last:
        return f"model fitted to the {fit_end:%d %b %Y} close" if fit_end else "prices as in build/pdfref/backtest"
    top = max(last.values())
    odd = [f"{SHORT[k]} {v.day} {v:%b}" for k, v in last.items() if v != top]
    return ((f"model fitted to the {fit_end.day} {fit_end:%b %Y} close; " if fit_end else "")
            + f"scored results use prices to the {top.day} {top:%b %Y} close" + (f" ({', '.join(odd)})" if odd else ""))


def gather(a, b):
    FD = load(ROOT / "tools" / "forward_daybyday.py", "fd_cal")
    SRG = load(ROOT / "tools" / "solar_return_generate.py", "srg_cal")
    res = FD.build(a, b)
    _, ms = SRG.NC.backtest("A")
    SRG.START_DATES[:] = [m["start"].astimezone(ET).date() for m in ms]
    atests = json.load(open(OUT / "author_forecasts_ET.json"))["tests"]
    mons = SRG.months(dt.datetime(2026, 10, 1), dt.datetime(2027, 2, 20))
    sr_days = {r["d"]: r for r in SRG.daily(a, b, mons, atests)}
    sr = dict(months=[m for m in mons if m["end"] and m["end"].date() > a and m["start"].date() <= b], hist=SRG.history(), daily=sr_days,
              episodes=[e for e in SRG.episodes(a, b, atests)], bt=SRG.backtest_daily(),
              scorecard=json.load(open(OUT / "author_forecasts_ET.json"))["forecasts"], atests=atests, month_of=SRG.month_of, all_months=mons)
    kart = json.load(open(OUT / "kartari_test_ET.json"))
    sr["jan"] = json.load(open(OUT / "kartari_jan2027_ET.json"))
    sr["gp"] = json.load(open(OUT / "global_predictions_ET.json"))
    yp = OUT / "yoga_claim_ET.json"                              # FinAstrology11 yoga claim (tools/yoga_claim.py), an outside forecast
    sr["yoga"] = json.load(open(yp)) if yp.exists() else None
    tp = OUT / "tithi_study_ET.json"                              # every tithi tested (tools/tithi_study.py)
    sr["tithi"] = json.load(open(tp)) if tp.exists() else None
    wp = OUT / "western_timing_rules_ET.json"                    # five traditional timing rules (tools/western_timing_rules.py), an outside forecast
    sr["wt"] = json.load(open(wp)) if wp.exists() else None
    sr["yf"] = {k: json.load(open(OUT / f"yoga_{k}_ET.json")) for k in YF_KEYS if (OUT / f"yoga_{k}_ET.json").exists()}   # yoga claim follow-ups
    sr["deep"] = deep_load()                                     # deep rule review (tools/deep_rule_review.py)
    sr["weeks"] = [json.load(open(f)) for f in sorted(OUT.glob("week_events_*_ET.json"))]   # frozen weeks of timed events (tools/deep_rule_week.py)
    sr["engine"] = json.load(open(OUT / "solar_return_engine_ET.json"))
    sr["gjc"] = json.load(open(OUT / "gold_jupiter_crash_ET.json"))
    sr["turns"] = json.load(open(OUT / "gold_turns_ET.json"))
    sr["jsg"] = json.load(open(OUT / "jupiter_saturn_gold_ET.json"))
    sr["nsl"] = json.load(open(OUT / "new_sources_leftover_ET.json"))
    sr["nst"] = json.load(open(OUT / "new_sources_test_ET.json"))
    sr["dds"] = [json.load(open(f)) for f in sorted(OUT.glob("deep_dive_2026-12-*_ET.json"))]
    sr["dds_nov"] = [json.load(open(f)) for f in sorted(OUT.glob("deep_dive_2026-11-*_ET.json"))]
    nr = OUT / "november_review_2026-11_ET.json"
    sr["nov"] = json.load(open(nr)) if nr.exists() else None
    bc = OUT / "bigday_clean_test_ET.json"
    sr["bigclean"] = json.load(open(bc)) if bc.exists() else None
    jo, jf = OUT / "january_2027_outlook_ET.json", OUT / "january_2027_calls_ET.json"
    sr["jan_outlook"] = json.load(open(jo)) if jo.exists() else None
    sr["jan_frozen"] = json.load(open(jf)) if jf.exists() else None
    sr["frozen_months"] = []                    # every 2027 month whose calls are frozen (tools/month_outlook.py), in month order
    for m in range(1, 13):
        f = OUT / f"{dt.date(2027, m, 1):%B}".lower().__add__("_2027_calls_ET.json")
        if f.exists():
            sr["frozen_months"].append((m, json.load(open(f))))
    set_tuning(sr["nov"])
    sr["fit_end"], sr["prices_to"] = FD.FIT_END, prices_to()
    sr["doc"] = doc_rows(json.load(open(OUT / "doc_dec2026_check_ET.json")), res)
    sr["bhadra"] = bhadra_windows(sr["doc"], res["days"])
    gkf = OUT / "gold_karaka_rules_ET.json"                      # the user's gold karaka rules (tools/gold_karaka_rules.py)
    sr["gk"] = json.load(open(gkf)) if gkf.exists() else None
    gtf = OUT / "gold_trading_test_ET.json"                       # our gold calls traded through the Aurum engine (gold_trading/run_test.py)
    sr["gt"] = json.load(open(gtf)) if gtf.exists() else None
    mtf = OUT / "miss_tracker_ET.json"                            # where the calls went wrong (tools/miss_tracker.py)
    sr["mt"] = json.load(open(mtf)) if mtf.exists() else None
    gsf = OUT / "gold_signals_2026-11-22_to_2027-12-31_ET.json"   # the gold signal table's coming calls (for the trading test's next dates)
    sr["gsig"] = json.load(open(gsf)) if gsf.exists() else None
    pmf = OUT / "december_postmortem_ET.json"                     # December so far and the Sensex 2-3 Dec post-mortem (tools/december_postmortem.py)
    sr["pm"] = json.load(open(pmf)) if pmf.exists() else None
    mp = OUT / "doc_dec2026_compare_ET.json"                     # the December table regenerated by us (tools/doc_dec2026_compare.py)
    sr["cmp"] = json.load(open(mp)) if mp.exists() else None
    cp = OUT / "doc_dec2026_coverage_ET.json"                    # every December entry of the 2026 document (tools/doc_dec2026_coverage.py)
    sr["cov"] = json.load(open(cp)) if cp.exists() else None
    sr["kartari"] = [dict(key=r["key"], title=r["title"], tone=r["tone"], basis=r["basis"], record=r["record"],
                          spans=[(dt.datetime.fromisoformat(u["frm_iso"]), dt.datetime.fromisoformat(u["to_iso"]), u["pair"]) for u in r["upcoming"]])
                     for r in kart["rules"] if r["key"] in ("b116", "b117")]
    track = dict(cp=json.load(open(OUT / "combined_probability_60d_ET.json")), m60=json.load(open(OUT / "model_check_60d_ET.json")),
                 nov=json.load(open(OUT / "daybyday_2026-11-01_to_2026-11-23_ET.json")))
    return res, sr, track, FD


def sensex_explainer(track):
    nov = track["nov"]
    tdays = [x for x in nov["days"] if "spx" in x["prob"] or "sensex" in x["prob"]]
    same = sum(1 for x in tdays if x["signals"].get("S&P 500", [{}])[0].get("sig") == x["signals"].get("BSE Sensex", [{}])[0].get("sig"))
    m60 = track["m60"]["markets"]
    lab = {k: {x["date"]: x["sig"] for x in m60[k]["rows"]} for k in ("spx", "sensex")}
    common = sorted(set(lab["spx"]) & set(lab["sensex"]))
    same60 = sum(lab["spx"][d] == lab["sensex"][d] for d in common)
    ups = nov["score"]["ups"]
    pooled = nov["score"]["pooled"]
    cp = track["cp"]["markets"]
    wf = {k: (cp[k]["walk_forward"]["up5"]["kept"] or cp[k]["walk_forward"]["up5"]["all"])["hit"] for k in ("spx", "sensex")}
    return dict(same_nov=same, n_nov=len(tdays), same60=same60, n60=len(common), ups=ups, pooled=pooled, wf=wf,
                move60={k: m60[k]["move"] for k in ("spx", "sensex")})


# ------------------------------------------------------------------ verification
def holiday_detail(days):
    """Closed days and early closes in the range, from the day records (US = S&P 500, gold and silver)."""
    def fmt(xs):
        return ", ".join(f"{dt.date.fromisoformat(x['date']).day} {dt.date.fromisoformat(x['date']):%b}" for x in xs) or "none"
    us = [x for x in days if any(m in x["closed"] for m in ("spx", "gold", "silver"))]
    ind = [x for x in days if "sensex" in x["closed"]]
    early = [x for x in days if x.get("early")]
    return f"US: {fmt(us)} closed; Sensex: {fmt(ind)} closed; early US closes {fmt(early)}"


def rule_record_check(days, page_html):
    """Every active rule shown with its record, or labelled as having none: the rendered "no scored record" cells
    must equal the rule-days without a scored record."""
    norec = sum(1 for x in days for r in x["rules"] if not any(r["record"].values()))
    cells = page_html.count("<td class='s'>no scored record</td>")
    return dict(name="Every active rule shown with its record (or marked as having none)", ok=cells == norec,
                detail=f"{sum(len(x['rules']) for x in days)} rule-days; {norec} have no scored record and {cells} are labelled so on the page")


def verify(res, sr, a, b):
    checks = []

    def add(name, ok, detail):
        checks.append(dict(name=name, ok=bool(ok), detail=detail))
    days = res["days"]
    ds = [dt.date.fromisoformat(x["date"]) for x in days]
    dchk = [c for d in sr.get("dds", []) for c in d["checks"]]
    add("Deep dive: every week's double checks pass (event times, counts, independent recount, coverage)", dchk and all(c["ok"] for c in dchk),
        f"{sum(c['ok'] for c in dchk)}/{len(dchk)} across {len(sr.get('dds', []))} weeks")
    nov = sr.get("nov")
    if nov:
        add("November review: the scorecard recount equals the day-by-day scorer", nov["check_fd"]["matched"] == nov["check_fd"]["of"],
            f"{nov['check_fd']['matched']} of {nov['check_fd']['of']} layer counts (that day and 5 sessions)")
        nchk = [c for d in sr.get("dds_nov", []) for c in d["checks"]]
        hist = {d.get("context", {}).get("history_end") for d in sr.get("dds_nov", [])}
        add("November deep dive: every week's double checks pass; its history ends 31 Oct 2026", nchk and all(c["ok"] for c in nchk) and hist == {"2026-10-31"},
            f"{sum(c['ok'] for c in nchk)}/{len(nchk)} across {len(sr.get('dds_nov', []))} weeks; history end {', '.join(sorted(map(str, hist)))}")
        add("November review: the long records stop before November", nov.get("hist_end") == "2026-10-31", f"tuning tests use data to {nov.get('hist_end')}")
    import calendar as _cal
    for mnum, jf in sr.get("frozen_months", []):
        label, ndays = f"{dt.date(2027, mnum, 1):%B}", _cal.monthrange(2027, mnum)[1]
        pubs = {mk: table_rows(OUT / f"{mk}_signals_2026-11-22_to_2027-12-31_ET.json") for mk in ("gold", "silver")}
        for mk in ("spx", "sensex"):
            pubs[mk] = table_rows(OUT / "market_signals_2026-11-23_to_2027-12-31_ET.json", mk)
        bad = [f"{x['date']} {mk}" for x in jf["days"] for mk in MKS
               if (pubs[mk].get(dt.date.fromisoformat(x["date"])) or ("No signal",))[0] != x["signals"][NAME[mk]][0]["sig"]]
        add(f"{label} 2027 calls frozen, and their labels equal the published tables", not bad and len(jf["days"]) == ndays,
            f"frozen {jf['frozen_at']}; {len(jf['days'])} days, sessions " + ", ".join(f"{SHORT[k]} {v}" for k, v in jf["sessions"].items()) + ("; " + "; ".join(bad[:5]) if bad else ""))
    bcj = sr.get("bigclean")
    if bcj:
        rep = {mk: bcj["markets"][mk]["full"]["reproduces_published"] for mk in ("spx", "sensex")}
        add("Big-day clean test: the same choice on all of 2000–2026 reproduces the published robust factors", all(rep.values()),
            ", ".join(f"{SHORT[mk]} {'yes' if v else 'no'} ({len(bcj['markets'][mk]['full']['factors'])} factors)" for mk, v in rep.items()) + f"; test period {bcj['test']}")
    its = sr["nsl"]["calendar"]["items"]
    add("New-source layer loaded, every item carries its test result", its and all(i.get("verdict") for i in its), f"{len(its)} items (BS Iyer, Tajika Nilakanthi, Hayanaratna); none used in the signals")
    yc = sr.get("yoga")
    if yc:
        miss = [x["date"] for x in days if any(mk in x["prob"] for mk in ("spx", "sensex")) and not yc_on(yc, dt.date.fromisoformat(x["date"]))]
        add("FinAstrology11 yoga claim (outside forecast): its checks pass and every S&P / Sensex session has its call", all(c["ok"] for c in yc["checks"]) and not miss,
            "; ".join(c["detail"] for c in yc["checks"]) + (f"; no call listed for {', '.join(miss)}" if miss else ""))
    cm = sr.get("cmp")
    if cm:
        sm = cm["summary"]
        add("December events table: every printed row regenerated by us", sm["missing"] == 0 and sm["same"] + sm["differs"] == sm["printed"],
            f"{sm['printed']} rows: {sm['same']} same, {sm['differs']} differ (the document's Saturn misprint), {sm['missing']} missing; {sm['ours_only']} of ours not printed")
    cv = sr.get("cov")
    if cv:
        miss = [f"{r['section'][:30]}: {' '.join(r['cells'])[:40]}" for r in cv["rows"] if r["status"] == "missing"]
        add("2026 document: every December row of every table is in the calendar", not miss,
            f"{sum(cv['totals'].values())} rows; " + ", ".join(f"{k} {v}" for k, v in cv["totals"].items()) + (f"; missing: {'; '.join(miss)}" if miss else ""))
    bw = sr.get("bhadra", [])
    bad = [str(w["start"]) for w in bw if not (dt.timedelta(hours=8) <= w["end"] - w["start"] <= dt.timedelta(hours=16)) or w["tone"] not in ("Positive", "Negative", "Neutral")
           or (w["tone"] != "Neutral" and w["tone"] != w["r1"]) or (w["tone"] == "Neutral" and w["r1"] == w["r2"])]
    add("Bhadra: every December window listed with a consistent tone and length", len(bw) >= 7 and not bad,
        f"{len(bw)} windows (" + ", ".join(f"{w['start']:%d %b} {w['tone']}" for w in bw) + ")" + (f"; check {', '.join(bad)}" if bad else ""))
    T = sr.get("tithi")
    if T:
        miss = [str(x["date"]) for x in days if any(mk in x["prob"] for mk in ("spx", "sensex")) and x["date"] not in T["sunrise_tithi"]]
        add("Tithi: every tithi tested and every S&P / Sensex session has its sunrise tithi", len(T["markets"]["spx"]["tithis"]) == 30 and not miss,
            f"60 tests, lowest BH q {T['lowest_q']['q']}" + (f"; missing {', '.join(miss)}" if miss else ""))
    if sr.get("wt") or sr.get("yf"):
        miss = [k for k in YF_KEYS if k not in sr.get("yf", {})]
        add("All findings: yoga follow-ups and the five traditional timing rules loaded", not miss and bool(sr.get("wt")),
            f"{len(sr.get('yf', {}))} of {len(YF_KEYS)} follow-up studies" + (f" (missing {', '.join(miss)})" if miss else "")
            + (f"; timing rules: {sr['wt']['family']['tests']} tests, {len(sr['wt']['sky_now'])} dated events" if sr.get("wt") else "; timing rules missing"))
    if sr.get("deep"):
        nw = sum(len(w["events"]) + len(w["sourced_beginning"]) for w in sr.get("weeks", []))
        add("Deep rule review loaded with its frozen weeks", bool(sr["deep"]["metals"].get("gold")) and bool(sr.get("weeks")),
            f"{len(sr.get('weeks', []))} week file(s), {nw} timed events")
    add("Every day present", ds == [a + dt.timedelta(days=i) for i in range((b - a).days + 1)], f"{len(ds)} days, {ds[0]} – {ds[-1]}")
    bad = []
    for x in days:
        d = dt.date.fromisoformat(x["date"])
        for mk in MKS:
            should = d.weekday() < 5 and mk not in x["closed"]
            if should != (mk in x["prob"]):
                bad.append(f"{d} {mk}")
    add("Market days and holidays consistent", not bad, "; ".join(bad) or holiday_detail(days))
    rng = [v for x in days for pr in x["prob"].values() for t in ("up1", "up5", "big") for v in (pr["all"][t],) if not (0 < v < 100)]
    far = [f"{x['date']} {mk} {t}" for x in days for mk, pr in x["prob"].items() for t in ("up1", "up5") if abs(pr["all"][t] - pr["base"][t]) > 15]
    add("Probabilities valid and near their base rates", not rng and not far, f"{sum(len(x['prob']) for x in days)} market-days; none outside 0–100% or more than 15 points from base")
    pub = {mk: table_rows(OUT / f"{mk}_signals_2026-11-22_to_2027-12-31_ET.json") for mk in ("gold", "silver")}
    for mk in ("spx", "sensex"):
        pub[mk] = table_rows(OUT / "market_signals_2026-11-23_to_2027-12-31_ET.json", mk)
    mism = []
    for x in days:
        d = dt.date.fromisoformat(x["date"])
        for mk in MKS:
            p = pub[mk].get(d)
            shown = x["signals"][NAME[mk]][0]
            if (p[0] if p else "No signal") != shown["sig"]:
                mism.append(f"{d} {mk}")
    add("Signal labels equal the published tables", not mism, "; ".join(mism[:6]) or "all days, all four markets")
    seen, dup = set(), 0
    for x in days:
        for c in x["changes"]:
            k = (c["kind"], c["text"], c["utc"][:16])
            dup += k in seen
            seen.add(k)
    add("No duplicated planetary changes", dup == 0, f"{len(seen)} changes listed")
    EPHE.init()
    worst = 0.0
    for x in days:
        d = dt.date.fromisoformat(x["date"])
        noon = dt.datetime(d.year, d.month, d.day, 12, tzinfo=ET).astimezone(dt.timezone.utc)
        jd = swe.julday(noon.year, noon.month, noon.day, noon.hour + noon.minute / 60)
        for p in x["positions"]:
            if p["planet"] not in ("Sun", "Moon", "Saturn"):
                continue
            k = {"Sun": swe.SUN, "Moon": swe.MOON, "Saturn": swe.SATURN}[p["planet"]]
            lon = EPHE.calc_ut_checked(jd, k, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0] % 360
            dg, mn = p["deg"].rstrip("'").split("°")
            shown = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"].index(p["sign"]) * 30 + int(dg) + int(mn) / 60
            worst = max(worst, abs((lon - shown + 180) % 360 - 180) * 60)
    add("Positions re-computed independently (Sun, Moon, Saturn, sidereal Lahiri, 12:00 ET)", worst <= 1.5, f"largest difference {worst:.2f} arc-minutes (display rounds down to whole minutes)")
    off = []
    for m in sr["all_months"]:
        if m["start"].date() < dt.date(2026, 10, 1):
            continue
        t = m["start"].astimezone(dt.timezone.utc)
        jd = swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600)
        sun = EPHE.calc_ut_checked(jd, swe.SUN, swe.FLG_SWIEPH)[0][0] % 30
        if abs(sun - 27.3) > 0.01:
            off.append(f"{m['start']:%d %b} {sun:.3f}°")
    add("Solar return months start at tropical Sun 27°18'", not off, "; ".join(off) or ", ".join(f"{m['start']:%d %b %Y %H:%M}" for m in sr["months"]))
    miss = [x["date"] for x in days if dt.date.fromisoformat(x["date"]).weekday() < 5 and "spx" in x["prob"] and dt.date.fromisoformat(x["date"]) not in sr["daily"]]
    add("A Solar return daily call for every S&P session", not miss, ", ".join(miss) or f"{len(sr['daily'])} sessions")
    if sr.get("doc"):
        timed = [r for r in sr["doc"]["rows"] if r["diffs"]]
        known = [r for r in timed if "Saturn Vehda" in r["event"]]
        off = [f"{r['event']} {r['start']}" for r in timed if r not in known and any(abs(z) > 2 for z in r["diffs"])]
        add("2026 document, December: printed times against our ephemeris", not off,
            f"{len(timed) - len(known)} of {len(timed)} timed rows within 2 minutes; the 2 Saturn vedha rows carry the document's own 20:54 misprint (its Saturn table says 05:02)"
            + (f"; off: {', '.join(off)}" if off else ""))
        v = sr["doc"]["validation"]
        add("Bhadra tone rule reproduces the document's 2026 Bhadra table", v["agree"] == v["matched"] and v["matched"] > 0, f"{v['agree']} of {v['matched']} rows")
    return checks


def scan_text(page_html):
    low = page_html.lower()
    return dict(author=not re.search(r"\bauthors?\b", low.replace("author_forecasts", "")), dasha_blocks="dasha chain" not in low and "pratyantar" not in low)


DOC_RULES = {"Uttra Falguni Nakshtra": ("b071_moon_in_uttara_phalguni", None), "Bhadra": ("sub_bhadra", "bhadra"),
             "Ekadashi on Friday": ("b065_ekadashi_on_friday", "cb"), "Moon Mercury in the same D9": ("sub_moon_mercury_in_the_same_navamsh", "Moon and Mercury in the same D9 (market hours)"),
             "Shukla Pratipada Vriddhi Tithi": ("b068_vriddhi_tithi_shukla_paksha", "cb"), "Rahu/Ketu Nakshtra on Thursday": ("sub_rahu_or_ketu_nakshatra_on_a_thursday", "Rahu or Ketu nakshatra on Thursday (market hours)"),
             "Apogee": ("b057_moon_apogee", "Apogee"), "Perigee": ("b058_moon_perigee", "Perigee"),
             "Shani Chandra Dwidwadash Yog along negative axis": ("b094_shani_chandra_dwidwadash_yog", "cb"), "Total Day": ("sub_total_days_in_year", None),
             "Shatbisha on Tuesday": ("b103_shatabhisha_on_tuesday", "cb"), "Vyatipath Yog in Panchak": ("b056_aindra_vaidhriti_or_vyatipata_yoga_in_panchak", "cb"),
             "Vargottam Mars": ("b006_not_an_ingress_view", "Vargottam Mars"), "Mercury alone in Mool Nakshtra": ("b098_mercury_in_mula", "Mercury in Mula"),
             "Shukla Trayodashi on Tuesday": ("b109_shukla_trayodashi_on_tuesday_or_saturday", "cb"), "Shukla Purnima Kshay Tithi": ("b066_kshay_tithi_shukla_paksha", "cb"),
             "Jupiter in Magha Nakshtra": ("b099_jupiter_in_magha_purva_phalguni_uttara_phalguni_or_hasta", None),
             "Mars ahead of Jupiter in the same sign": ("b086_mars_ahead_of_jupiter_same_sign", "Mars ahead of Jupiter in the same sign"),
             "Saturn Vehda of Purva Shada": ("b136_saturn_nakshatra_vedh", None), "Saturn Vehda of Hast": ("b136_saturn_nakshatra_vedh", None),
             "Rahu does Vedh of Ashlesha, Vishaka and Shravan": ("b137_rahu_vedha_unreached", None)}
DOC_NOTES = {"Saturn Vehda of Hast": "printed 20:54 repeats the 9 Oct time; the document's own Saturn table (p.33) gives 11 Dec 05:02, the station, which we compute at 05:01",
             "Saturn Vehda of Purva Shada": "ends at Saturn's station (11 Dec 05:01 IST), not 20:54 as printed (see above)",
             "Mercury alone in Mool Nakshtra": "the Sun is also in Mula (Sagittarius 0°–13°20′) from 15 Dec, so Mercury is not literally alone; tested without the 'alone' condition",
             "Bhadra": "tone by the document's own sec-142 rule (karana parity, day/night opening at Mumbai, Moon's loka); our implementation agrees with the document's 2026 Bhadra table on all 99 rows",
             "Moon Mercury in the same D9": "printed only within Indian market hours (09:15–15:30 IST); windows outside those hours (8, 11–12, 19 and 25 Dec) are not printed",
             "Uttra Falguni Nakshtra": "the inference refers to the document's Uttara Phalguni sub-table (row number and signs) and names no market direction we can test; scored as a volatility marker",
             "Total Day": "a turning-date marker with no direction; not testable as a call",
             "Jupiter in Magha Nakshtra": "'1st 15 days bearish' applied to 31 Oct – 15 Nov; nothing left in December",
             "Rahu does Vedh of Ashlesha, Vishaka and Shravan": "'explained separately'; our catalogue's Rahu Nakshatra Vedha and Rahu-in-Dhanishta rules cover it and run all December"}


def _ist(day_s, t_s):
    if not t_s:
        return None
    return dt.datetime.strptime(f"{day_s} {t_s}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo("Asia/Kolkata"))


def _parse_ours(x, ref=None):
    """Our IST time ('13 Dec 05:01') as a datetime; the year is the one that puts it nearest the row's date `ref`
    (a 1 Jan time for a 31 Dec row is the next year)."""
    if not x or not isinstance(x, dict):
        return None
    ref = ref or dt.date(2026, 12, 1)
    best = None
    for y in (ref.year - 1, ref.year, ref.year + 1):
        t = dt.datetime.strptime(f"{y} " + x["ist"], "%Y %d %b %H:%M").replace(tzinfo=ZoneInfo("Asia/Kolkata"))
        if best is None or abs((t.date() - ref).days) < abs((best.date() - ref).days):
            best = t
    return best


def doc_rows(j, res):
    cb = {x["rule_id"]: x for x in json.load(open(OUT / "calendar_rules_backtest_2000-2026_ET.json"))["rules"]}
    present = collections.defaultdict(set)
    for x in res["days"]:
        for r in x["calendar"]:
            present[r["rule_id"]].add((r["market"], "condition only" if r["verdict"] == "condition only" else "with its verdict"))
    tests = j["tests"]
    out = []
    for p in j["printed"]:
        rid, src = DOC_RULES.get(p["event"], (None, None))
        key = f"{p['event']}|{p['start']}"
        ours = j["timings"].get(key)
        diffs = []
        if ours:
            ref = dt.date.fromisoformat(p["start"]) if re.match(r"\d{4}-\d\d-\d\d", p["start"] or "") else None
            pairs = [(_ist(p["start"], p["start_time"]), _parse_ours(ours[0], ref) if len(ours) > 0 else None)]
            end_day = p["end"] if p["end"] and re.match(r"\d{4}-\d\d-\d\d", p["end"]) else p["start"]
            pairs.append((_ist(end_day, p["end_time"]), _parse_ours(ours[1], dt.date.fromisoformat(end_day) if re.match(r"\d{4}-\d\d-\d\d", end_day or "") else ref)
                          if len(ours) > 1 else None))
            for a, b in pairs:
                if a and b:
                    diffs.append(round((b - a).total_seconds() / 60))
        rec = {}
        if src == "cb" and rid in cb:
            for mk in ("spx", "sensex"):
                r = cb[rid].get(mk)
                if r and r.get("kind") == "direction" and r["worked"] is not None:
                    rec[mk] = dict(text=f"{r['worked']}/{r['worked'] + r['failed']} ({r['hit_rate']}% vs {r['base_rate']}%), p {r['p_value']}", ok=bool(r["p_value"] is not None and r["p_value"] < 0.05 and r["hit_rate"] > r["base_rate"]))
        elif src == "bhadra":
            k = {"positive": "Bhadra, positive by the document's rule", "negative": "Bhadra, negative by the document's rule"}.get(p["tone"] or "")
            if k:
                src = k
        if src in tests:
            t = tests[src]
            for mk in ("spx", "sensex"):
                a = t[mk]["all"]
                dec = a["worked"] + a["failed"]
                if dec:
                    h1, h2 = t[mk]["h1"], t[mk]["h2"]
                    ok = bool(a["p_value"] is not None and a["p_value"] < 0.05 and h1["hit_rate"] and h2["hit_rate"] and h1["hit_rate"] > h1["base_rate"] and h2["hit_rate"] > h2["base_rate"])
                    rec[mk] = dict(text=f"{a['worked']}/{dec} ({a['hit_rate']}% vs {a['base_rate']}%), p {a['p_value']}", ok=ok)
        pres = sorted(present.get(rid, set()))
        out.append(dict(p, rid=rid, ours=ours, diffs=diffs, rec=rec, present=pres, note=DOC_NOTES.get(p["event"], ""),
                        bhadra=(ours[2] if p["event"] == "Bhadra" and ours and len(ours) > 2 else None)))
    return dict(rows=out, validation=j["bhadra_validation"], bhadra_dec=j["bhadra_dec"], tests=tests, sunrise=j["timings"].get("_sunrise", {}))


def doc_html(doc):
    rows = doc["rows"]
    timed = [r for r in rows if r["diffs"]]
    big = [r for r in timed if any(abs(x) > 5 for x in r["diffs"])]
    o = ["<h2 id='doc'>Check against the 2026 document: December (pp.292–293)</h2>",
         "<div class='callout'><ul>"
         f"<li><b>{len(rows)} printed rows.</b> {len(timed)} carry times we can compute; {len(timed) - len(big)} of them agree with our ephemeris within "
         f"{max((abs(x) for r in timed if r not in big for x in r['diffs']), default=0)} minutes (the printed times are IST, truncated to the minute).</li>"
         "<li><b>Printed-time errors in the document:</b> the Saturn vedha change is printed at 11 Dec 20:54, but the document's own Saturn table gives 05:02 (Saturn's station; "
         "ours 05:01). The November table's “Mercury and Venus both retrograde, 24 Oct – 11 Dec” also contradicts the document's own station tables (Mercury direct 13 Nov 21:25, "
         "Venus 14 Nov 05:59), which is why December does not reprint it.</li>"
         "<li><b>Printed only when markets are open in India:</b> Bhadra on 13, 20 and 26 Dec and Moon–Mercury D9 outside 09:15–15:30 IST are computed by us but not printed.</li>"
         f"<li><b>Bhadra tone:</b> our implementation of the document's own rule agrees with its 2026 Bhadra table on {doc['validation']['agree']} of {doc['validation']['matched']} rows.</li>"
         "<li><b>Do the stated directions work?</b> Of the December rows with a testable direction, only negative Bhadra held on the Sensex (bearish, both halves); "
         "with about 18 tests run, one such pass is expected by chance. Everything else is at chance or the wrong way.</li>"
         "<li><b>How our calendar shows them:</b> rows the calendar layer scores as a direction appear in each day's calendar rows; the rest appeared only as “condition only”. "
         "Each December day below now lists the document's rows with their check.</li></ul></div>"]
    o.append("<div class='wrap'><table><thead><tr><th>Printed (IST)</th><th>Event</th><th>Document says</th><th>Our time (IST / ET)</th><th class='n'>Diff</th>"
             "<th>In our calendar</th><th>S&amp;P record</th><th>Sensex record</th></tr></thead><tbody>")
    for r in rows:
        pr = f"{r['start'][8:]}-{r['start'][5:7]} {r['start_time']}" + (f" → {r['end'][8:] + '-' + r['end'][5:7] if re.match(r'\d{4}', r['end'] or '') else r['end']} {r['end_time']}" if r["end"] or r["end_time"] else "")
        ours = ""
        if r["ours"]:
            ours = " → ".join(f"{x['ist']} / {x['et']} ET" for x in r["ours"][:2] if isinstance(x, dict))
            if r["bhadra"]:
                ours += f" · tone {r['bhadra']}"
        diff = ", ".join(f"{x:+d} min" for x in r["diffs"]) or "–"
        pres = ", ".join(f"{SHORT.get(m, m)} ({k})" for m, k in r["present"]) or "not shown"

        def rc(mk, r=r):
            x = r["rec"].get(mk)
            return f"<span class='{'t-up' if x['ok'] else ''}'>{E(x['text'])}</span>{' ✓ holds' if x['ok'] else ''}" if x else "<span class='s'>–</span>"
        o.append(f"<tr><td class='n'>{E(pr)}</td><td>{E(r['event'])}{'<div class=s>' + E(r['note']) + '</div>' if r['note'] else ''}</td><td>{chip(r['inference'][:40], tone(r['tone'] or r['inference']))}</td>"
                 f"<td class='s'>{E(ours) or '–'}</td><td class='n'>{diff}</td><td class='s'>{E(pres)}</td><td class='s'>{rc('spx')}</td><td class='s'>{rc('sensex')}</td></tr>")
    o.append("</tbody></table></div><p class='s'>Records: 2000–2026, standard method; a bearish row is right when the market fell, a bullish (Positive) row when it rose. "
             "“Holds” = p &lt; 0.05 and better than normal in both halves. Rows the document marks Neutral, sector-only or “explained separately” have no market direction to test.</p>")
    return "".join(o)


def doc_on(doc, d):
    out = []
    for r in doc["rows"]:
        s0 = dt.date.fromisoformat(r["start"])
        e0 = dt.date.fromisoformat(r["end"]) if re.match(r"\d{4}-\d\d-\d\d", r["end"] or "") else s0
        if s0 <= d <= e0 and (s0.month == 12 or d.month == 12) or s0 == d:
            out.append(r)
    return out


# ------------------------------------------------------------------ helpers
def kartari_on(sr, d):
    """Paap Kartari windows (2026 document B116 / B117) covering any part of day d (ET)."""
    d0 = dt.datetime.combine(d, dt.time(0), ET)
    d1 = d0 + dt.timedelta(days=1)
    out = []
    for k in sr.get("kartari", []):
        for a, b, pair in k["spans"]:
            if a < d1 and b > d0:
                out.append(dict(k, frm=a, to=b, pair=pair))
    return out


def krec(k):
    parts = []
    for mk in ("spx", "sensex"):
        r = k["record"][mk]["all"]
        parts.append(f"{SHORT[mk]} {r['worked']}/{r['worked'] + r['failed']} ({r['hit_rate']}% vs {r['base_rate']}%, p {r['p_value']})")
    big = "; ".join(f"big days {k['record'][mk]['big_in']}% vs {k['record'][mk]['big_all']}% ({SHORT[mk]})" for mk in ("spx", "sensex"))
    return "; ".join(parts) + "; " + big



def tone(t):
    t = (t or "").lower()
    return "up" if t.startswith(("bull", "support", "up", "helps")) else "dn" if t.startswith(("bear", "pressure", "weak", "down", "hurts")) else "vo" if t.startswith("volat") else "nt"


def chip(text, cls, title=""):
    return f"<span class='chip {cls}'{f' title={chr(34)}{E(title)}{chr(34)}' if title else ''}>{E(text)}</span>"


def pct(v):
    return "–" if v is None else f"{v:.0f}%"


def lab_short(sig):
    s = sig["sig"]
    if s in ("Bullish", "Bearish"):
        return f"{s} {sig['st'][0] if sig['st'] else ''}".strip()
    return s if s != "No signal" else "—"


def tithi_txt(n):
    return tithi_name(n) if n in (15, 30) else f"{'Shukla' if n <= 15 else 'Krishna'} {tithi_name(n)}"


def key_events(x):
    out = []
    for c in x["changes"]:
        body = c["text"].split(" ")[0].split("–")[0]
        if c["kind"] in MAJOR or (c["kind"] == "nakshatra change" and body in SLOW + ("Mars",)):
            if body == "Moon" and c["kind"] not in ("lunation", "eclipse"):
                continue
            t = f"{c['text']} ({c['et'].split(' ')[3]} ET)"
            if t not in out:
                out.append(t)
    return out


def icon(x):
    ic = ""
    kinds = {c["kind"] for c in x["changes"]}
    txt = " ".join(c["text"] for c in x["changes"])
    if "Full Moon" in txt:
        ic += "○"
    if "New Moon" in txt:
        ic += "●"
    if "station" in kinds:
        ic += "⟲"
    if any(c["kind"] == "sign change" and not c["text"].startswith("Moon") for c in x["changes"]):
        ic += "→"
    return ic


# ------------------------------------------------------------------ page
CSS = """
:root{--bg:#f5f7fa;--fg:#1b2330;--mut:#5d6878;--line:#e1e6ee;--soft:#f0f3f7;--card:#ffffff;--up:#167a3a;--upbg:#e3f6e8;--dn:#c72a33;--dnbg:#fde9ea;
--vo:#9a6200;--vobg:#fff4d1;--nt:#5d6878;--ntbg:#edf0f4;--acc:#2f5bd3;--accbg:#e8eefc;--we:#f7f9fb;--hol:#fff3e6;--shadow:0 1px 2px rgba(20,30,50,.06),0 2px 8px rgba(20,30,50,.05);
--hero1:#1e3a8a;--hero2:#4f46e5;--today:#f59e0b;color-scheme:light}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0b0f17;--fg:#e4e9f1;--mut:#97a2b3;--line:#232b38;--soft:#141a24;--card:#111722;
--up:#4ccb73;--upbg:#13291c;--dn:#ff6b70;--dnbg:#341619;--vo:#e3ad3c;--vobg:#30250f;--nt:#97a2b3;--ntbg:#1a212c;--acc:#7c9cff;--accbg:#1a2340;--we:#0e131c;--hol:#2a1d10;
--shadow:0 1px 2px rgba(0,0,0,.4),0 2px 10px rgba(0,0,0,.25);--hero1:#172554;--hero2:#3730a3;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0b0f17;--fg:#e4e9f1;--mut:#97a2b3;--line:#232b38;--soft:#141a24;--card:#111722;--up:#4ccb73;--upbg:#13291c;--dn:#ff6b70;--dnbg:#341619;
--vo:#e3ad3c;--vobg:#30250f;--nt:#97a2b3;--ntbg:#1a212c;--acc:#7c9cff;--accbg:#1a2340;--we:#0e131c;--hol:#2a1d10;--shadow:0 1px 2px rgba(0,0,0,.4),0 2px 10px rgba(0,0,0,.25);
--hero1:#172554;--hero2:#3730a3;color-scheme:dark}
*{box-sizing:border-box} html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:14.5px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;-webkit-font-smoothing:antialiased}
main{max-width:1280px;margin:0 auto;padding:20px 20px 60px}
h1{font-size:26px;line-height:1.25;margin:0 0 8px;letter-spacing:-.01em}
h2{font-size:19px;margin:44px 0 14px;padding:0 0 0 12px;border-left:4px solid var(--acc);letter-spacing:-.005em;scroll-margin-top:64px}
h3{font-size:15.5px;margin:22px 0 8px;scroll-margin-top:64px} [id]{scroll-margin-top:64px}
p{margin:6px 0} a{color:var(--acc);text-decoration:none} a:hover{text-decoration:underline}
.mut{color:var(--mut)} .s{font-size:12.5px;color:var(--mut)}
.top{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--card) 88%,transparent);backdrop-filter:saturate(1.4) blur(10px);-webkit-backdrop-filter:saturate(1.4) blur(10px);
border-bottom:1px solid var(--line);box-shadow:var(--shadow)}
.top nav{max-width:1280px;margin:0 auto;padding:8px 20px;display:flex;gap:10px;align-items:center;font-size:13px}
.top nav>b{white-space:nowrap;font-size:14px;padding-right:10px;border-right:1px solid var(--line)}
.top nav>b::before{content:"☉ ";color:var(--acc)}
.top .links{display:flex;gap:2px;overflow-x:auto;scrollbar-width:none;flex:1;min-width:0;-webkit-mask-image:linear-gradient(90deg,#000 92%,transparent);mask-image:linear-gradient(90deg,#000 92%,transparent)}
.top .links::-webkit-scrollbar{display:none}
.top .links a{white-space:nowrap;padding:5px 10px;border-radius:999px;color:var(--mut);font-weight:500}
.top .links a:hover{background:var(--soft);color:var(--fg);text-decoration:none} .top .links a.on{background:var(--accbg);color:var(--acc)}
.top button,.tool button{font:inherit;font-size:12.5px;padding:5px 12px;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:999px;cursor:pointer;white-space:nowrap}
.top button:hover,.tool button:hover{border-color:var(--acc);color:var(--acc)}
.hero{margin:4px 0 8px;padding:24px 26px;border-radius:16px;color:#fff;background:linear-gradient(120deg,var(--hero1),var(--hero2));box-shadow:var(--shadow)}
.hero h1{color:#fff} .hero .mut{color:rgba(255,255,255,.82);max-width:980px} .hero a{color:#fff;text-decoration:underline}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:18px 0 0}
.stat{border-radius:12px;padding:10px 14px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);font-size:12.5px;color:rgba(255,255,255,.85)}
.stat b{display:block;font-size:22px;color:#fff;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.callout{border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:12px;padding:12px 18px;background:var(--card);margin:12px 0;box-shadow:var(--shadow)}
.callout ul{margin:6px 0} .callout li{margin:5px 0}
.chip{display:inline-block;padding:0 8px;border-radius:999px;font-size:11.5px;line-height:20px;margin:1px 2px 1px 0;white-space:nowrap;font-weight:600;letter-spacing:.01em}
.up{color:var(--up);background:var(--upbg)} .dn{color:var(--dn);background:var(--dnbg)} .vo{color:var(--vo);background:var(--vobg)} .nt{color:var(--nt);background:var(--ntbg)}
.t-up{color:var(--up);font-weight:600} .t-dn{color:var(--dn);font-weight:600} .t-vo{color:var(--vo);font-weight:600}
.wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;background:var(--card);border:1px solid var(--line);border-radius:12px;margin:8px 0 14px;box-shadow:var(--shadow)}
table{border-collapse:collapse;width:100%;margin:0}
.wrap table{margin:0} th,td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:var(--soft);font-weight:600;font-size:11.5px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut);white-space:nowrap}
tbody tr:last-child td{border-bottom:0} tbody tr:hover td{background:color-mix(in srgb,var(--acc) 5%,transparent)}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:12.5px;color:var(--mut);margin:8px 0;align-items:center}
.cal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:8px;margin:8px 0 10px}
.cal .hd{font-size:11px;color:var(--mut);text-align:center;font-weight:700;text-transform:uppercase;letter-spacing:.06em;padding:2px 0}
.cell{border:1px solid var(--line);border-radius:12px;padding:8px 9px;min-height:122px;background:var(--card);font-size:12px;overflow:hidden;box-shadow:var(--shadow);
transition:transform .12s ease,box-shadow .12s ease,border-color .12s ease}
.cell:not(.out):hover{transform:translateY(-2px);border-color:var(--acc);box-shadow:0 6px 18px rgba(20,30,60,.12)}
.cell.we{background:var(--we);box-shadow:none} .cell.hol{background:var(--hol)} .cell.out{visibility:hidden}
.cell.today{border:2px solid var(--today);box-shadow:0 0 0 3px color-mix(in srgb,var(--today) 22%,transparent)}
.cell.today .dt a::after{content:" · today";color:var(--today);font-size:11px;font-weight:700}
.cell.past{opacity:.62}
.cell .dt{display:flex;justify-content:space-between;font-weight:700;font-size:13.5px;margin-bottom:1px} .cell .dt a{color:var(--fg)} .cell .ic{color:var(--acc);font-weight:700}
.cell .mn{color:var(--mut);font-size:11px;margin-bottom:5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cell .row{display:flex;justify-content:space-between;gap:4px;align-items:center;padding:1px 0} .cell .row span.k{color:var(--mut);font-size:11px;min-width:44px}
.cell .row>span:last-child{font-variant-numeric:tabular-nums}
details.day{border:1px solid var(--line);border-radius:12px;margin:10px 0;background:var(--card);box-shadow:var(--shadow);overflow:hidden}
details.day>summary{cursor:pointer;padding:12px 16px 12px 40px;list-style:none;position:relative}
details.day>summary::-webkit-details-marker{display:none}
details.day>summary::before{content:"";position:absolute;left:17px;top:19px;width:7px;height:7px;border-right:2px solid var(--mut);border-bottom:2px solid var(--mut);transform:rotate(-45deg);transition:transform .15s}
details.day[open]>summary::before{transform:rotate(45deg);top:16px}
details.day>summary:hover{background:var(--soft)}
details.day>summary .h{font-weight:700} details.day[open]>summary{border-bottom:1px solid var(--line);background:var(--soft)}
details.day.today{border:2px solid var(--today)}
details.day .body{padding:8px 18px 14px} details.day .wrap{box-shadow:none}
details.sub{margin:8px 0} details.sub>summary{cursor:pointer;color:var(--acc);font-size:13.5px;font-weight:500}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px} ul{margin:6px 0;padding-left:20px} li{margin:3px 0}
.ok{color:var(--up);font-weight:700} .bad{color:var(--dn);font-weight:700}
.tool input[type=search]{font:inherit;font-size:13px;padding:7px 12px!important;border-radius:999px!important}
.tool input[type=search]:focus{outline:2px solid var(--accbg);border-color:var(--acc)!important}
#totop{position:fixed;right:18px;bottom:18px;z-index:30;width:40px;height:40px;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--fg);
box-shadow:var(--shadow);cursor:pointer;font-size:18px;opacity:0;pointer-events:none;transition:opacity .2s}
#totop.show{opacity:1;pointer-events:auto} #totop:hover{color:var(--acc);border-color:var(--acc)}
@media (max-width:860px){main{padding:14px 16px 60px}.hero{padding:18px 16px;border-radius:12px}h1{font-size:21px}h2{font-size:17px;margin-top:34px}
.top nav{padding:6px 12px;gap:8px}.top nav>b{display:none}
.cal{grid-template-columns:1fr}.cal .hd{display:none}.cell{min-height:0}.cell.out{display:none}.cell.we:not(.today){display:none}.grid2{grid-template-columns:1fr}
.stats{grid-template-columns:repeat(2,1fr)}.cell:not(.out):hover{transform:none}}
@media print{.top,.tool,#totop{display:none}.hero{color:#000;background:none;box-shadow:none;border:1px solid #ccc}.hero h1,.stat b{color:#000}.hero .mut,.stat{color:#333}
details.day{break-inside:avoid}.wrap,.cell,.callout,details.day{box-shadow:none}}
"""

JS = """
function setAll(open){document.querySelectorAll('details.day,details.sub').forEach(d=>d.open=open)}
function theme(){const r=document.documentElement;const cur=r.getAttribute('data-theme');const dark=matchMedia('(prefers-color-scheme: dark)').matches;
r.setAttribute('data-theme',(cur?cur==='dark':dark)?'light':'dark')}
function filt(v){v=v.toLowerCase();document.querySelectorAll('details.day').forEach(d=>{d.style.display=!v||d.textContent.toLowerCase().includes(v)?'':'none'})}
function byHash(h){try{return document.getElementById(decodeURIComponent(h.replace(/^#/,'')))}catch(e){return null}}
if(location.hash){const el=byHash(location.hash);if(el&&el.tagName==='DETAILS')el.open=true}
document.querySelectorAll('a[href^="#d"]').forEach(a=>a.addEventListener('click',()=>{const el=byHash(a.getAttribute('href'));if(el)el.open=true}))
;(function(){const t=new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
document.querySelectorAll('.cell .dt a[href^="#d"]').forEach(a=>{const d=a.getAttribute('href').slice(2);const c=a.closest('.cell');if(d===t)c.classList.add('today');else if(d<t)c.classList.add('past')});
const dc=document.getElementById('d'+t);if(dc)dc.classList.add('today')})();
;(function(){const links=[...document.querySelectorAll('.top .links a')];const map=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));
const hs=[...map.keys()].map(k=>document.getElementById(k)).filter(Boolean);if(!('IntersectionObserver' in window))return;
const io=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){links.forEach(l=>l.classList.remove('on'));const a=map.get(e.target.id);if(a){a.classList.add('on');a.scrollIntoView({block:'nearest',inline:'nearest'})}}})},{rootMargin:'-70px 0px -75% 0px'});
hs.forEach(h=>io.observe(h))})();
;(function(){const b=document.getElementById('totop');if(!b)return;addEventListener('scroll',()=>b.classList.toggle('show',scrollY>800),{passive:true});b.onclick=()=>scrollTo({top:0})})();
"""


def read_trust(sr, wf):
    nov = sr.get("nov")
    if not nov:
        return ("<li><b>What each market line shows:</b> our signal-table label (Bullish / Bearish with High, Moderate or Low strength), and the combined model's chance of a rise "
                "over the next 5 sessions. Green and red mean at least 2 points above or below that market's normal rate.</li>"
                "<li>Historical five-session call accuracy from retrospective validation, 2013–2026. "
                + ", ".join(f"{SHORT[k]} {v}%" if v is not None else f"{SHORT[k]} no calls" for k,v in wf.items())
                + ". Future probabilities remain unverified.</li>")
    t = nov["tuning"]
    lab = {mk: (t["labels"][mk].get("walk_forward") or t["labels"][mk])["rows"]["Any strength|d1"] for mk in MKS}
    CL = {"spx": "Model call (2+ points from normal), all layers",
          "sensex": "Model call (2+ points from normal), all layers",
          "gold": "Model call (2+ points from normal), all layers", "silver": "Model call (2+ points from normal), all layers"}
    md = {mk: t["model"][mk]["rows"][CL[mk]] for mk in MKS}
    keep = next((r.get("keep", []) for r in nov["recommendations"] if r["id"] == "big_days"), [])
    return ("<li><b>What each market line shows:</b> our signal-table label (Bullish / Bearish with High, Moderate or Low strength; <b>Low labels are grey</b>: a lean, not a day call) "
            "and the combined model's chance of a rise over the next 5 sessions, <b>no longer coloured</b> (changed after the <a href='#nov'>November 2026 review</a>).</li>"
            "<li><b>How much to trust it:</b> retrospective comparisons for 2013–2026. Future probabilities are unverified. "
            "Labels, right vs chance: " + ", ".join(f"{SHORT[mk]} {lab[mk]['hit']}% vs {lab[mk]['exp']}%" for mk in MKS)
            + ". One-session model calls: " + ", ".join((f"{SHORT[mk]} {md[mk]['hit']}% vs {md[mk]['exp']}%" if md[mk]["n"] else f"{SHORT[mk]} no calls") for mk in MKS)
            + ". Treat every label and probability as a leaning. " + big_sentence(nov, keep) + "</li>")


def big_sentence(nov, keep):
    rec = next((r for r in nov["recommendations"] if r["id"] == "big_days"), {})
    ok = rec.get("vol_ok")
    if ok is None:
        return (f"The big-day chance counts only for the {', '.join(SHORT[m] for m in keep) or '—'}; the volatility factors (S&amp;P, Sensex) did mark more big days "
                "in both halves of 2000–2026.")
    by = {}
    for mk, v in ok.items():
        for f in v:
            by.setdefault(f, []).append(SHORT[mk])
    good = " and ".join(f"{E(f)} ({' and '.join(m)})" for f, m in by.items()) or "no factor"
    model = (f"the model's big-day chance counts only for the {', '.join(SHORT[m] for m in keep)}" if keep else "the model's big-day chance is shown as untested for every market")
    return (f"<b>Big days:</b> in a clean test (factors chosen on 2000–2013 only, scored 2013–2026) only {good} kept marking more big days; the other volatility factors "
            f"are in sample only, and {model} (<a href='#bigclean'>details</a>).")


def market_cell(x, mk, sr_day=None):
    pr = x["prob"].get(mk)
    sig = x["signals"][NAME[mk]][0]
    if not pr:
        return f"<div class='row'><span class='k'>{SHORT[mk]}</span><span class='s'>{'closed' if mk in x['closed'] else ''}</span></div>"
    p5, b5 = pr["all"]["up5"], pr["base"]["up5"]
    pc = model_cls(p5, b5)
    return (f"<div class='row'><span class='k'>{SHORT[mk]}</span>{chip(lab_short(sig), lab_cls(sig, mk), lab_title(sig, mk))}<span class='{pc}' title='chance of a rise over the next 5 sessions'>{p5:.0f}%</span></div>")


def day_summary(x, sr_day):
    bits = []
    for mk in ("spx", "sensex", "gold", "silver"):
        pr = x["prob"].get(mk)
        sig = x["signals"][NAME[mk]][0]
        if pr:
            bits.append(f"{SHORT[mk]} {lab_short(sig)} · {pr['all']['up5']:.0f}% up/5d")
        elif mk in x["closed"]:
            bits.append(f"{SHORT[mk]} closed ({x['closed'][mk]})")
    if sr_day:
        bits.append(f"Solar return {sr_day['call']}")
    return " | ".join(bits)


def page(res, sr, track, checks, a, b, generated):
    days = res["days"]
    sx = sensex_explainer(track)
    nbusy = {mk: sum(1 for x in days if mk in x["prob"]) for mk in MKS}
    o = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         f"<title>FinAstro Calendar 2026</title><style>{CSS}</style></head><body>"]
    o.append("<div class='top'><nav><b>FinAstro calendar</b><div class='links'><a href='#all'>All findings</a><a href='#read'>Read first</a><a href='#nov'>November review</a><a href='#decsofar'>December so far</a><a href='#golddec'>Gold December</a><a href='#keys'>Key dates</a><a href='#grid'>Calendar</a>"
             "<a href='#spans'>Signal spans</a><a href='#sr'>Solar return</a><a href='#goldk'>Gold karakas</a><a href='#goldtrade'>Gold trading test</a><a href='#ns'>New sources</a><a href='#dd'>Deep dive</a>"
             + ("<a href='#yoga'>Yoga claim</a>" if sr.get("yoga") else "")
             + ("<a href='#tithi'>Tithi &amp; Bhadra</a>" if sr.get("tithi") else "") + ("<a href='#yf'>Yoga follow-ups</a>" if sr.get("yf") else "") + ("<a href='#wt'>Timing rules</a>" if sr.get("wt") else "") + ("<a href='#deep'>Deep review</a>" if sr.get("deep") else "")
             + ("<a href='#doccmp'>December table</a>" if sr.get("cmp") else "") + ("<a href='#doc26all'>2026 document</a>" if sr.get("cov") else "") + "<a href='#jan'>January 2027</a><a href='#days'>Day by day</a><a href='#trust'>Track record</a><a href='#checks'>Checks</a>"
             "</div><button onclick='theme()' title='Switch light / dark'>Light / dark</button></nav></div><button id='totop' title='Back to top'>↑</button><main>")
    o.append(f"<div class='hero'><h1>Market astrology calendar, {a:%d %b} – {b:%d %b %Y}</h1>"
             f"<p class='mut'>S&amp;P 500, BSE Sensex, gold and silver. Dates and times US Eastern (IST also shown for changes). Sidereal Lahiri, mean node, whole-sign drishti; "
             f"Solar return uses tropical signs, as its method does. Built {generated}; {price_note(sr.get('fit_end'), sr.get('prices_to', {}))}. Market prices and astrology only.</p>")
    nrules = sum(len(x["rules"]) for x in days)
    o.append("<div class='stats'>" + "".join(f"<div class='stat'><b>{v}</b>{E(k)}</div>" for k, v in (
        ("days", len(days)), ("S&P sessions", nbusy["spx"]), ("Sensex sessions", nbusy["sensex"]), ("gold / silver sessions", nbusy["gold"]),
        ("rule-days checked", nrules), ("planetary changes", sum(len(x["changes"]) for x in days)))) + "</div></div>")
    # read first
    cp = track["cp"]["markets"]
    wf = {mk: (cp[mk]["walk_forward"]["up5"]["kept"] or cp[mk]["walk_forward"]["up5"]["all"])["hit"] for mk in MKS}
    today = min(max(a, dt.datetime.now(ET).date()), b)
    o.append(findings_html(sr, track, days, today, b))
    o.append("<h2 id='read'>Read this first</h2><div class='callout'><ul>" + read_trust(sr, wf) +
             "<li><b>Solar return</b> is the NYSE monthly solar-return method you shared. Its daily calls here are generated by us the Solar return way; they reproduce 8 of the 9 days "
             "Solar return called, but over 1928–2026 the same rule was at chance.</li>"
             "<li><b>What has shown some edge:</b> Jupiter sextile Venus (bullish over 5 sessions), the bearish calendar fortnight rule “Three Saturdays in Shukla Paksha”, "
             + ("two volatility factors, Venus retrograde and Jupiter–Pluto 5/9 (more big days, no direction; they passed a clean test) "
                if TUNE["vol_clean"] else "robust volatility factors (more big days, no direction) ")
             + "and the Mars–Jupiter–node lead (a lead, not proven).</li>"
             "<li><b>Paap Kartari:</b> Jupiter is hemmed by Ketu and Mars (2026 document B117) from 16 Nov to 31 Jan 2027, and Mercury enters Paap Kartari "
             "(B116) on 1 Jan 2027. Their 2000–2026 records are in each day's notes, and January is checked market by market in the January 2027 section: Mercury's version held up as bearish on the Sensex only; Jupiter's showed more big days, "
             "not significant. Shubh Kartari is in none of our sources; tested anyway, it did not work and is not used.</li>"
             "<li><b>Not used:</b> dashas (tested, no edge; parked at your request), news and fundamentals. Outside forecasts (Global Predictions"
             + (", the <a href='#yoga'>FinAstrology11 yoga claim</a>" if sr.get("yoga") else "")
             + (", the <a href='#wt'>five traditional timing rules</a>" if sr.get("wt") else "") + ") are scored, not used.</li></ul></div>")
    o.append(nov_html(sr))
    o.append(dec_html(sr.get("pm"), sr))
    o.append(golddec_html(sr, days, b))
    # key dates
    o.append("<h2 id='keys'>Key dates</h2><div class='wrap'><table><thead><tr><th>Date</th><th>What happens</th><th>Markets</th></tr></thead><tbody>")
    for x in days:
        d = dt.date.fromisoformat(x["date"])
        ev = key_events(x)
        extra = []
        if x["closed"]:
            extra.append("Closed: " + ", ".join(f"{NAME[k]} ({v})" for k, v in x["closed"].items()))
        if x["early"]:
            extra.append(x["early"])
        for m in sr["months"]:
            if m["start"].date() == d:
                extra.append(f"Solar return month starts {m['start']:%H:%M ET}: {m['asc']} rising, reading “{m['reading']}”")
        for e in sr["episodes"]:
            if e["frm"] == d and e["rule"] not in ("Mars retrograde",) and "with Mars-Ketu" not in e["rule"]:
                verb = "active" if d == a else "begins"
                extra.append(f"Solar return rule {verb}: {e['rule']}" + (f" (to {e['to']:%d %b})" if e["to"] != e["frm"] else " (last day)" if d == a else ""))
        for r in doc_on(sr["doc"], d):
            if dt.date.fromisoformat(r["start"]) == d:
                held = [SHORT[k] for k, v in r["rec"].items() if v["ok"]]
                extra.append(f"2026 document: {r['event']} ({r['inference']})" + (f" — held up on the {', '.join(held)} since 2000" if held else ""))
        for k in GJC_KEYS:
            for a_, b_ in sr["gjc"]["spans"].get(k, []):
                if b_ == x["date"] and dt.date.fromisoformat(b_) < b:
                    extra.append(f"Gold Jupiter note: “{k}” ends")
                if a_ == x["date"] and x["date"] != str(a):
                    extra.append(f"Gold Jupiter note: “{k}” begins")
        if x["date"] == "2026-12-11":
            extra.append("Saturn stations direct (Pisces 13.7°): gold bottom-watch marker (Saturn direct station within ±30 days at 7 of 24 past gold bottoms)")
        for f in sr["gp"]["forecasts"]:
            if f["start"] == x["date"] and f["kind"] != "fade":
                extra.append(f"Global Predictions window begins ({f['period']}): {f['text'][:90]}…")
        prev = days[days.index(x) - 1] if days.index(x) else None
        if prev and prev["mjn"] and not x["mjn"]:
            extra.append("Mars–Jupiter–Ketu conjunction in Leo ends (crash lead off)")
        for k in sr.get("kartari", []):
            for ka, kb, pair in k["spans"]:
                if ka.date() == d or (days.index(x) == 0 and ka.date() < d < kb.date()):
                    extra.append(f"{k['title'].split(' (')[0]} ({pair}) {'begins' if ka.date() == d else 'active'}, to {kb:%d %b %Y}")
                if kb.date() == d:
                    extra.append(f"{k['title'].split(' (')[0]} ends {kb:%H:%M ET}")
        if days.index(x) == 0 and x["mjn"]:
            extra.append("Mars–Jupiter–Ketu together in Leo (crash lead active)")
        for w in x["watch"]:
            if w["exact"] == x["date"]:
                extra.append(f"Big-move watch ({SHORT.get(w['market'], w['market'])}) exact: {w['factor'].replace('Event: ', '').replace('Rule: ', '').split(' [')[0]}")
        if not ev and not extra:
            continue
        sig = "; ".join(f"{SHORT[mk]} {lab_short(x['signals'][NAME[mk]][0])}" for mk in MKS if x["signals"][NAME[mk]][0]["sig"] != "No signal")
        o.append(f"<tr><td class='n'><a href='#d{x['date']}'>{d:%a %d %b}</a></td><td>{E('; '.join(ev + extra))}</td><td class='s'>{E(sig)}</td></tr>")
    o.append("</tbody></table></div>")
    # calendar grid
    o.append("<h2 id='grid'>Calendar</h2><div class='legend'>" + chip("Bullish", "up") + chip("Bearish", "dn") + chip("Volatile", "vo") + chip("—", "nt")
             + ("<span>H / M / L = strength; grey L = a Low label, a lean only · % = chance of a rise over the next 5 sessions (not coloured: no edge out of sample) · "
                if TUNE["low_grey"] else "<span>H / M / L = strength · % = chance of a rise over the next 5 sessions · ")
             + "○ full Moon · ● new Moon · ⟲ station · → sign change</span></div>")
    by = {x["date"]: x for x in days}
    mstart = dt.date(a.year, a.month, 1)
    while mstart <= b:
        mend = (mstart.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
        lo, hi = max(a, mstart), min(b, mend)
        o.append(f"<h3>{mstart:%B %Y}</h3><div class='cal'>" + "".join(f"<div class='hd'>{w}</div>" for w in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")))
        d = lo - dt.timedelta(days=lo.weekday())
        while d <= hi + dt.timedelta(days=6 - hi.weekday()):
            x = by.get(str(d)) if lo <= d <= hi else None
            if not x:
                o.append("<div class='cell out'></div>")
            else:
                cls = "hol" if x["closed"] else "we" if d.weekday() >= 5 else ""
                pan = x["panchang"]
                srd = sr["daily"].get(d)
                body = "".join(market_cell(x, mk) for mk in MKS) if d.weekday() < 5 else "<div class='s'>weekend</div>"
                if srd:
                    body += f"<div class='row'><span class='k'>Solar ret.</span>{chip(srd['call'], tone(srd['call']), srd['why'])}</div>"
                hol = f"<div class='s'>{E('; '.join(f'{SHORT[k]} closed' for k in x['closed']))}</div>" if x["closed"] else ""
                o.append(f"<div class='cell {cls}'><div class='dt'><a href='#d{x['date']}'>{d:%a %d}</a><span class='ic'>{icon(x)}</span></div>"
                         f"<div class='mn'>☾ {E(pan['moon_nakshatra'])} · {E(tithi_txt(pan['tithi']))}</div>{hol}{body}</div>")
            d += dt.timedelta(days=1)
        o.append("</div>")
        mstart = mend + dt.timedelta(days=1)
    # signal spans
    o.append("<h2 id='spans'>Signal spans by market</h2><p class='s'>Consecutive trading days with the same table label. Reasons are the qualifying rules that set the label.</p>"
             "<div class='wrap'><table><thead><tr><th>Market</th><th>Dates</th><th>Label</th><th>Why</th></tr></thead><tbody>")
    for mk in MKS:
        cur = None
        spans = []
        for x in days:
            if mk not in x["prob"]:
                continue
            sg = x["signals"][NAME[mk]][0]
            key = (sg["sig"], sg["st"], sg["why"])
            if cur and cur["key"] == key:
                cur["to"] = x["date"]
            else:
                cur = dict(key=key, frm=x["date"], to=x["date"])
                spans.append(cur)
        for sp in spans:
            s, st, why = sp["key"]
            if s == "No signal":
                continue
            f0, t0 = dt.date.fromisoformat(sp["frm"]), dt.date.fromisoformat(sp["to"])
            o.append(f"<tr><td>{NAME[mk]}</td><td class='n'>{f0:%a %d %b}" + ("" if f0 == t0 else f" – {t0:%a %d %b}") + f"</td><td>{chip((s + ' ' + (st or '')).strip(), tone(s))}</td><td class='s'>{E(why)}</td></tr>")
    o.append("</tbody></table></div>")
    # solar return section
    o.append("<h2 id='sr'>Solar return</h2>")
    o.append("<div class='wrap'><table><thead><tr><th>Solar month (ET)</th><th>Ascendant</th><th>Ascendant lord</th><th>8th house</th><th>10th house</th><th>Reading</th><th>This reading since 1928</th></tr></thead><tbody>")
    for m in sr["months"]:
        hb = sr["hist"]["by"].get(m["reading"], {})
        rec = f"{hb.get('n', 0)} months, S&P up {hb.get('up')}%, average {hb.get('mean', 0):+.2f}%" if hb else "–"
        o.append(f"<tr><td class='n'>{m['start']:%d %b %Y %H:%M} → {m['end']:%d %b %Y}</td><td>{E(m['asc'])}</td><td>{m['lord']}: {E(m['lord_pos'])}</td><td>{E(', '.join(m['h8']) or '–')}</td>"
                 f"<td>{E(', '.join(m['h10']) or '–')}</td><td>{chip(m['reading'], tone(m['reading']))}</td><td class='s'>{E(rec)}</td></tr>")
    allm = sr["hist"]["all"]
    o.append(f"</tbody></table></div><p class='s'>All {allm['n']} solar months 1928–2026: S&amp;P up {allm['up']}%, average {allm['mean']:+.2f}%. Readings use only the indications "
             "Solar return has stated (debilitated ascendant lord, Mars with Ketu or another malefic in the 8th: bearish; Venus or Jupiter in the 10th: moderates).</p>")
    eng = sr.get("engine")
    if eng:
        names = {"A": "A tropical monthly", "B": "B sidereal monthly", "C": "C tropical annual ÷ 12", "D": "D sidereal annual ÷ 12"}
        o.append("<h3>Solar return engine: four calculation models (your 24 Nov spec)</h3><div class='wrap'><table><thead><tr><th>Model</th><th>Chart now</th><th>Rubric</th>"
                 "<th>Next chart</th><th>Rubric</th><th class='n'>1928–2026: calls right vs always bullish</th></tr></thead><tbody>")
        for m in "ABCD":
            rows = eng["forward"][m]
            cur = [r for r in rows if dt.datetime.strptime(r["start"], "%a %d %b %Y %H:%M").date() <= a][-1:] or rows[:1]
            nxt = [r for r in rows if dt.datetime.strptime(r["start"], "%a %d %b %Y %H:%M").date() > a][:1]
            x = eng["models"][m]["all"]

            def cell(r):
                if not r:
                    return "<td>–</td><td>–</td>"
                r = r[0]
                return (f"<td class='n'>{E(r['start'])} ({E(r['asc'])} rising)</td><td>{chip(r['score']['call'] + ' ' + format(r['score']['net'], '+d'), tone(r['score']['call']))}"
                        f"<div class='s'>{E('; '.join(i['name'] for i in r['score']['items']) or 'no aspect in orb')}</div></td>")
            o.append(f"<tr><td>{names[m]}</td>{cell(cur)}{cell(nxt)}<td class='n t-dn'>{x['hit']}% vs {x['always_bull']}%</td></tr>")
        o.append("</tbody></table></div><p class='s'>Rubric: orb-weighted Sun□Mars, Mars☌Ketu, Mars□Uranus, Saturn–Sun hard aspects, Mercury in Pisces (bearish) against Jupiter⚹Venus, "
                 "Jupiter△Sun, Venus△Jupiter (bullish). All four models call the 19 Nov chart bearish and the December chart bullish, but over 1,186 months every model's calls were "
                 "right less often than simply calling every month up. With the working natal time (10:10 LMT, Sun 27°17′39″) the 19 Dec chart has Virgo rising; with 27°18′ "
                 "(8 minutes later) Libra — so the house-based reading of that month depends on the birth time. Details in solar_return_engine_ET.html.</p>")
    o.append("<h3>Solar return's own forecasts</h3><div class='wrap'><table><thead><tr><th>Period</th><th>Forecast</th><th>Status</th><th>Detail</th></tr></thead><tbody>")
    for f in sr["scorecard"]:
        o.append(f"<tr><td>{E(f['period'])}<div class='s'>made {E(f['made'])}</div></td><td>{E(f['text'])}</td><td><b>{E(f['score']['status'])}</b></td><td class='s'>{E(f['score']['detail'])}</td></tr>")
    o.append("</tbody></table></div><h3>Solar return transit rules in this period</h3><div class='wrap'><table><thead><tr><th>Rule</th><th>Active</th><th>S&amp;P since 1928 (each episode once, next 5 sessions)</th><th>Big days</th></tr></thead><tbody>")
    for e in sr["episodes"]:
        t = e["record"]
        rec = f"up {t['eps_up5']}% vs {t['eps_exp5']}% (p {t['eps_p']})" if t else "–"
        big = f"{t['big']} vs {t['exp_big']} expected" if t else "–"
        span = f"{e['frm']:%a %d %b}" + ("" if e["frm"] == e["to"] else f" – {e['to']:%a %d %b}")
        o.append(f"<tr><td>{E(e['rule'])}</td><td class='n'>{span}</td><td class='s'>{E(rec)}</td><td class='s'>{E(big)}</td></tr>")
    bt = sr["bt"]
    o.append(f"</tbody></table></div><p class='s'>Daily call rule: the bearish aspects (Sun square Mars within 3°, Mars–Ketu within 5°) come first; Jupiter sextile Venus within 1° is bullish; "
             f"Mars square Uranus alone is volatile; otherwise the month's reading. Over 1928–2026: bullish calls right {bt['Bullish']['d1']}% same day / {bt['Bullish']['d5']}% over 5 sessions; "
             f"bearish calls right {bt['Bearish']['d1']}% / {bt['Bearish']['d5']}%; the S&amp;P rose on {bt['_base']['up1']}% of days and over {bt['_base']['up5']}% of 5-session spans.</p>")
    sr_jsg[:] = [sr["jsg"]]
    o.append(gjc_html(sr["gjc"]))
    if sr.get("gk"):
        o.append(gk_html(sr["gk"], days, today, b))
    if sr.get("gt"):
        o.append(gt_html(sr["gt"]) + gt_next_html(sr["gt"], sr.get("gsig")))
    o.append(ns_html(sr))
    if sr.get("dds"):
        o.append(dd_intro(sr["dds"]))
        for dd in sr["dds"]:
            o.append(dd_html(dd))
    o.append(gp_html(sr["gp"]))
    if sr.get("yoga"):
        o.append(yc_html(sr["yoga"], b))
    if sr.get("tithi"):
        o.append(tithi_html(sr["tithi"], today, b, {(mk, x["date"]): v for x in days for mk, v in x["closed"].items()}))
        o.append(bhadra_html(sr["doc"], sr["bhadra"]))
    if sr.get("yf"):
        o.append(yf_html(sr["yf"], sr.get("yoga")))
    if sr.get("wt"):
        o.append(wt_html(sr["wt"]))
    if sr.get("deep"):
        o.append(deep_html(sr))
    o.append(doc_html(sr["doc"]))
    if sr.get("cmp"):
        o.append(cmp_html(sr["cmp"]))
    if sr.get("cov"):
        o.append(cov_html(sr["cov"]))
    o.append(jan_html(sr["jan"], sr.get("jan_outlook")))
    # day by day
    o.append("<h2 id='days'>Day by day</h2><div class='tool' style='display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px'>"
             "<button onclick='setAll(true)'>Open all</button><button onclick='setAll(false)'>Close all</button>"
             "<input type='search' placeholder='Filter days (e.g. Venus, Bearish, Ekadashi)' oninput='filt(this.value)' style='flex:1;min-width:200px;padding:4px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg)'></div>")
    for x in days:
        o.append(day_html(x, sr, res))
    # track record
    o.append(trust_html(track, sx, sr.get("nov")))
    # checks
    o.append("<h2 id='checks'>Verification</h2><div class='wrap'><table><thead><tr><th>Check</th><th>Result</th><th>Detail</th></tr></thead><tbody>")
    for c in checks:
        o.append(f"<tr><td>{E(c['name'])}</td><td class='{'ok' if c['ok'] else 'bad'}'>{'pass' if c['ok'] else 'FAIL'}</td><td class='s'>{E(c['detail'])}</td></tr>")
    o.append("</tbody></table></div>")
    o.append("<h2>Sources and methods</h2><ul class='s'>"
             "<li>Rules: TA, KD, the 2026 document, your notes and Brihat Samhita (the catalogue), each with its 2000–2026 backtest (PROJECT_KNOWLEDGE.md §6); the 2026 calendar layer with its own backtest.</li>"
             "<li>Signal tables: gold and silver (tools/gold_signal_table.py), S&amp;P and Sensex (tools/market_signal_table.py): only rules that held in both halves of 2000–2026.</li>"
             f"<li>Combined model fitted from 2007 through {res['fit_end']}. Published signals are display only. {res['validation']}</li>"
             "<li>Solar return: NYSE monthly solar returns (tropical Sun at 27°18', New York), its stated indications and transit rules; generated by tools/solar_return_generate.py.</li>"
             "<li>Paap Kartari: the 2026 document's B116 (Mercury) and B117 (Jupiter), hemming as defined in config/conventions.yaml, tested by tools/kartari_test.py; TA's stricter Mercury version is in the catalogue.</li>"
             "<li>Model v1.0: Brihat Samhita Ch.41 with BPHS Shadbala and Ashtakavarga (gold only; silver has no sign in Ch.41).</li>"
             "<li>Holidays: NYSE (26 Nov, 25 Dec; early closes 27 Nov, 24 Dec), BSE (24 Nov Guru Nanak Jayanti, 25 Dec), COMEX (no settlement 26 Nov, 25 Dec).</li>"
             f"<li>Generated by tools/calendar_2026.py on {generated}.</li></ul></main><script>{JS}</script></body></html>")
    return "".join(o)


GRID_NOTE = ("≈ = found on a 10-minute grid (exact degree aspects, pada changes, whole-sign aspects beginning or ending): the moment falls in the "
             "10 minutes before the time shown. Every other time is computed to the minute.")


def change_row(c):
    """One row of a day's planetary changes; a time found on the 10-minute grid (exact is False) is marked ≈."""
    ap = "≈" if c.get("exact") is False else ""
    return (f"<tr><td class='n'>{ap}{E(c['et'].split(' ', 3)[3])}</td><td class='s'>{ap}{E(c['ist'].split(' ', 3)[3])}</td><td>{E(c['kind'])}</td>"
            f"<td>{E(c['text'])}</td><td class='s'>{E(c['pos'])}</td></tr>")


def day_html(x, sr, res):
    d = dt.date.fromisoformat(x["date"])
    pan = x["panchang"]
    srd = sr["daily"].get(d)
    head = f"{d:%A %d %B %Y}"
    sub = f"☾ {pan['moon_nakshatra']} · {tithi_txt(pan['tithi'])} · {day_summary(x, srd)}"
    o = [f"<details class='day' id='d{x['date']}'><summary><span class='h'>{E(head)}</span>{' ' + chip('holiday', 'vo') if x['closed'] else ''}"
         f"{' ' + chip('early close', 'vo') if x['early'] else ''}<div class='s'>{E(sub)}</div></summary><div class='body'>"]
    ev = key_events(x)
    if ev:
        o.append(f"<p><b>Sky today:</b> {E('; '.join(ev))}</p>")
    # markets
    if any(mk in x["prob"] for mk in MKS):
        o.append("<h3>Markets</h3><div class='wrap'><table><thead><tr><th>Market</th><th>Table label</th><th class='n'>Up that day</th><th class='n'>Up over 5 sessions</th>"
                 "<th class='n'>Big day</th><th>Supported rules (bullish / bearish)</th><th>Also</th></tr></thead><tbody>")
        for mk in MKS:
            pr = x["prob"].get(mk)
            if not pr:
                o.append(f"<tr><td>{NAME[mk]}</td><td colspan='6' class='s'>{'closed: ' + E(x['closed'][mk]) if mk in x['closed'] else 'weekend'}</td></tr>")
                continue
            sg = x["signals"][NAME[mk]][0]

            def p(t, pr=pr, mk=mk):
                v, bb, k = pr["all"][t], pr["base"][t], pr["kept"][t]
                if t == "big" and mk not in TUNE["big_ok"]:
                    return f"<span class='mut'>{v:.0f}%</span><div class='s'>normal {bb:.0f}% · untested</div>"
                cls = "" if t == "big" else model_cls(v, bb)
                return f"<span class='{cls}'>{v:.0f}%</span><div class='s'>normal {bb:.0f}%" + (f" · kept {k:.0f}%" if k is not None else "") + "</div>"
            tl = x["tally"][mk]
            also = []
            cal = [c for c in x["calendar"] if c["market"] == mk and c["verdict"].startswith(("Bullish", "Bearish"))]
            if cal:
                also.append("calendar: " + ", ".join(f"{c['verdict']}" for c in cal))
            if x["vol"].get(mk):
                also.append("volatility factor: " + ", ".join(f + (f" ({vol_status(mk, f)})" if TUNE["vol_clean"] else "") for f in x["vol"][mk]))
            ws = list(dict.fromkeys(w["factor"].replace("Event: ", "").replace("Rule: ", "").replace("State: ", "").split(" [")[0] for w in x["watch"] if w["market"] == mk))
            if ws:
                also.append(f"big-move watch{TUNE['watch_note']} ({len(ws)}): " + "; ".join(ws[:3]) + (" …" if len(ws) > 3 else ""))
            if mk == "gold":
                gk = gjc_on(sr["gjc"], d)
                if gk:
                    also.append("Jupiter note: " + ", ".join(gk))
                v1 = x["v1"]
                also.append(f"Model v1.0: {v1['bias']} (confidence {v1['confidence']})")
            if mk == "spx" and x["mjn"]:
                also.append("Mars–Jupiter–Ketu lead active")
            if mk in ("spx", "sensex"):
                for k in kartari_on(sr, d):
                    also.append(f"{k['title'].split(' (')[0]} ({k['pair']})")
            sup = (f"<span class='t-up'>{len(tl['bull'])}</span> / <span class='t-dn'>{len(tl['bear'])}</span>"
                   + (f"<div class='s'>{E('; '.join(tl['bull'][:4]))}{' …' if len(tl['bull']) > 4 else ''}</div>" if tl["bull"] else "")
                   + (f"<div class='s'>− {E('; '.join(tl['bear'][:4]))}</div>" if tl["bear"] else ""))
            o.append(f"<tr><td><b>{NAME[mk]}</b></td><td>{chip((sg['sig'] + ' ' + (sg['st'] or '')).strip(), lab_cls(sg, mk))}<div class='s'>{E(lab_title(sg, mk))}</div></td>"
                     f"<td class='n'>{p('up1')}</td><td class='n'>{p('up5')}</td><td class='n'>{p('big')}</td><td>{sup}</td><td class='s'>{E('; '.join(also)) or '–'}</td></tr>")
        o.append("</tbody></table></div>")
    nsd = ns_on(sr, d)
    if nsd:
        o.append("<h3>New-source rules (tested; information only, not in the signals)</h3><ul class='s'>"
                 + "".join(f"<li>{E(i['when'])} {E(i['text'])} <span class='mut'>[{E(i['rule'])}: {E(i['verdict'])}]</span></li>" for i in nsd) + "</ul>")
    for dd in sr.get("dds", []):
        o.append(dd_day(dd, x["date"]))
    # solar return
    sr_lines = []
    if srd:
        sr_lines.append(f"<b>Daily call:</b> {chip(srd['call'], tone(srd['call']))} <span class='s'>{E(srd['why'])}</span>")
    m = sr["month_of"](sr["all_months"], d)
    if m:
        sr_lines.append(f"<b>Month</b> {m['start']:%d %b} – {m['end']:%d %b}: {E(m['asc'])} rising → {chip(m['reading'], tone(m['reading']))}")
    for f in x["author"]["forecasts"]:
        sr_lines.append(f"<b>Forecast:</b> {E(f)}")
    rules = []
    for r in x["author"]["rules"]:
        t = sr["atests"].get(r)
        name = r.split(" – ")[0]
        rules.append(name + (f" (since 1928: up {t['eps_up5']}% vs {t['eps_exp5']}% over 5 sessions)" if t else ""))
    sr_lines.append(f"<b>Transit rules active:</b> {E('; '.join(rules) or 'none')} <span class='s'>{E(x['author']['detail'])}</span>")
    dl = []
    for r in doc_on(sr["doc"], d):
        recs = "; ".join(f"{SHORT[mk]} {v['text']}{' — holds' if v['ok'] else ''}" for mk, v in r["rec"].items()) or "no testable market direction"
        tm = ("time " + ", ".join(f"{z:+d} min" for z in r["diffs"]) + " vs ours") if r["diffs"] else ""
        dl.append(f"<li>{chip(r['inference'][:30], tone(r['tone'] or r['inference']))} <b>{E(r['event'])}</b>"
                  f"{(' — tone by its rule: ' + E(r['bhadra'])) if r['bhadra'] else ''} <span class='s'>{E(tm)}{' · ' if tm else ''}record 2000–2026: {E(recs)}</span></li>")
    for oo, a_, b_ in cmp_on(sr.get("cmp"), d):
        dl.append(f"<li>{chip(oo['inference'][:30], tone(oo['inference']))} <b>{E(oo['event'])}</b> <span class='s'>{a_:%a %d %b %H:%M} – {b_:%a %d %b %H:%M} ET (ours; "
                  f"not printed by the document: {E(oo['reason'])})</span></li>")
    if dl:
        o.append("<h3>2026 document, December table</h3><ul>" + "".join(dl) + "</ul>")
    cl = cov_lines(sr.get("cov"), d)
    if cl:
        o.append("<h3>2026 document, other tables</h3><ul>" + "".join(cl) + "</ul>")
    for f in gp_on(sr["gp"], d):
        sr_lines.append(f"<b>Global Predictions</b> (outside forecast, {E(f['period'])}): {E(f['text'])} <span class='s'>status: {E(f['score']['status'])}</span>")
    yrow = yc_on(sr.get("yoga"), d)
    if yrow:
        sr_lines.append(yc_line(sr["yoga"], yrow))
    if sr.get("tithi"):
        tl = ti_line(sr["tithi"], d)
        if tl:
            sr_lines.insert(0, tl)
    bl = bh_line(sr["doc"], sr.get("bhadra", []), d)
    if bl:
        sr_lines.insert(1 if sr_lines and sr_lines[0].startswith("<b>Tithi</b>") else 0, bl)
    wl = wt_line(sr.get("wt"), d)
    if wl:
        sr_lines.append(wl)
    dl = dw_line(sr, d)
    if dl:
        sr_lines.append(dl)
    o.append("<h3>Tithi, Bhadra, Solar return and outside forecasts</h3><ul>" + "".join(f"<li>{s}</li>" for s in sr_lines) + "</ul>")
    # sky
    rows = "".join(f"<tr><td>{E(p['planet'])}</td><td>{E(p['sign'])} {E(p['deg'])}</td><td>{E(p['nakshatra'])}</td><td>{E(navamsa_of(p))}</td><td>{'R' if p['retro'] else ''}</td>"
                   f"<td>{E(p['dignity'])}{' combust' if p['combust'] else ''}</td><td class='n'>{p['speed']}</td></tr>" for p in x["positions"])
    grp = "; ".join(f"{k}: {', '.join(v)}" for k, v in pan["groups"].items())
    o.append(f"<details class='sub'><summary>Sky at 12:00 ET and panchang</summary><p class='s'>{E(pan['weekday'])} (day lord {E(pan['day_lord'])}) · tithi {E(tithi_txt(pan['tithi']))} · "
             f"Moon in {E(pan['moon_nakshatra'])} · yoga {E(YOGA_NAMES[pan['yoga'] - 1])} · together: {E(grp) or '–'}</p><div class='wrap'><table><thead><tr><th>Body</th><th>Sidereal position</th>"
             f"<th>Nakshatra-pada</th><th>D9</th><th>R</th><th>Dignity</th><th class='n'>°/day</th></tr></thead><tbody>{rows}</tbody></table></div></details>")
    ch = "".join(change_row(c) for c in x["changes"])
    approx = any(c.get("exact") is False for c in x["changes"])
    o.append(f"<details class='sub'><summary>Every planetary change today ({len(x['changes'])})</summary><div class='wrap'><table><thead><tr><th>ET</th><th>IST</th><th>Kind</th>"
             f"<th>Change</th><th>Detail</th></tr></thead><tbody>{ch}</tbody></table></div>" + (f"<p class='s'>{GRID_NOTE}</p>" if approx else "") + "</details>")
    # rules
    for setname, label in (("general", "Market rules (S&P and Sensex)"), ("gold", "Gold rules"), ("silver", "Silver rules")):
        rs = [r for r in x["rules"] if r["set"] == setname]
        if not rs:
            continue
        rs.sort(key=lambda r: (not any(v and v["status"] in GOOD for v in r["record"].values()), r["tone"], r["title"]))
        ng = sum(1 for r in rs if any(v and v["status"] in GOOD for v in r["record"].values()))
        body = ""
        for r in rs:
            recs = "; ".join(f"{SHORT.get(k, k)}: {v['text']} [{v['status']}]" for k, v in r["record"].items() if v) or "no scored record"
            good = any(v and v["status"] in GOOD for v in r["record"].values())
            body += (f"<tr><td>{chip(r['tone'], tone(r['tone']))}</td><td>{'<b>' if good else ''}{E(r['title'])}{'</b>' if good else ''}</td><td class='s'>{E(r['kind'])}<br>{E(r['span'])}{E(' · ' + r['score_label']) if 'score_label' in r else ''}</td>"
                     f"<td class='s'>{E(recs)}</td><td class='s'>{E(r['refs'])}</td></tr>")
        o.append(f"<details class='sub'><summary>{label}: {len(rs)} active, {ng} with a supported record</summary><div class='wrap'><table><thead><tr><th>Tone</th><th>Rule</th>"
                 f"<th>When</th><th>Record 2000–2026 [status]</th><th>Source</th></tr></thead><tbody>{body}</tbody></table></div></details>")
    if x["calendar"]:
        body = "".join(f"<tr><td>{NAME[c['market']]}</td><td>{E(c['verdict'])}</td><td class='s'>{E(c['provenance'] or c['rule_id'])}</td><td class='s'>{E(c['record'])} {E(c['status'])}</td></tr>"
                       for c in x["calendar"])
        o.append(f"<details class='sub'><summary>Calendar-layer rows ({len(x['calendar'])})</summary><div class='wrap'><table><thead><tr><th>Market</th><th>Verdict</th><th>Rule</th>"
                 f"<th>Record 2000–2026</th></tr></thead><tbody>{body}</tbody></table></div></details>")
    other = []
    for w in x["windows"]:
        other.append(f"<li><b>{E(w['src'])}:</b> {E(w['text'])}</li>")
    v1 = x["v1"]
    other.append(f"<li><b>Model v1.0 (gold):</b> {E(v1['bias'])}, S {v1['S']}, V {v1['V']}, confidence {E(v1['confidence'])}; for: {E(', '.join(v1['agree']) or '–')}; "
                 f"against: {E(', '.join(v1['against']) or '–')}. Shadbala ratios: {E(', '.join(f'{k} {v:.2f}' for k, v in x['shadbala'].items()))}</li>")
    cl = "; ".join(f"{n}: gochara {dd['gochara']}, Chandra bala {dd['chandra']}, Tara bala {dd['tara']}" for n, dd in x["dasha"].items())
    other.append(f"<li><b>Classical layers (S&amp;P; your request, flagged):</b> {E(cl)}</li>")
    for k in kartari_on(sr, d):
        other.append(f"<li><b>{E(k['title'])}</b>, {E(k['pair'])}, {k['frm']:%d %b %H:%M} – {k['to']:%d %b %Y %H:%M} ET: {E(k['basis'])}. "
                     f"Record 2000–2026 as {k['tone'].lower()}: {E(krec(k))}.</li>")
    if x["mjn"]:
        other.append(f"<li><b>Mars and Jupiter with {E(x['mjn'])}:</b> the crash lead is active (3 of 13 episodes since 1928 fell 15%+; a lead, not proven).</li>")
    o.append("<details class='sub'><summary>Other analyses</summary><ul>" + "".join(other) + "</ul></details>")
    o.append("</div></details>")
    return "".join(o)


def jan_html(j, jo=None):
    """January 2027 preview: Mercury in Paap Kartari (B116) on the S&P and the Sensex (tools/kartari_jan2027.py), and the
    update after the November review (tools/january_2027_outlook.py)."""
    o = ["<h2 id='jan'>January 2027: Mercury in Paap Kartari</h2>"]
    if jo:
        v = jo["verdicts"]
        o.append(f"<div class='callout'><b>Update ({E(jo['made'][:10])}), after the November review:</b><ul>"
                 + "".join(f"<li><b>{NAME[mk]}:</b> {E(v[mk]['summary'])}</li>" for mk in MKS)
                 + "</ul>Mercury's Paap Kartari is bearish on the Sensex in general, but in January Jupiter aspects Mercury in every window, which B116 reads as volatile "
                   "both ways; past windows like that were neither bearish nor more volatile (table below). No big-day factor that passed the clean test is active in January. "
                 + f"January's calls were frozen on {E(jo['frozen']['frozen_at'])} so the month can be scored afterwards like November. Call by call, with the evidence: "
                   "<a href='calendar_2027_NY_master.html#dd2027'>2027 calendar → Deep dive: January 2027</a>.</div>")
        kb = jo["kartari"]["b116"]["markets"]
        o.append("<div class='wrap'><table><thead><tr><th>Mercury Paap Kartari windows 2000–2026</th><th class='n'>S&amp;P big days vs expected</th><th class='n'>Sensex big days vs expected</th></tr></thead><tbody>"
                 + "".join(f"<tr><td>{E(name)}</td>" + "".join(f"<td class='n'>{kb[mk]['big_test'][name]['big']} vs {kb[mk]['big_test'][name]['exp']} (×{kb[mk]['big_test'][name]['lift']}, p {kb[mk]['big_test'][name]['p']})</td>" for mk in ("spx", "sensex")) + "</tr>"
                           for name in kb["spx"]["big_test"])
                 + "</tbody></table></div><p class='s'>Days of ±2% inside each window, against the number expected from that year's own rate.</p>")
    o += [
         "<p class='s'>2026 document B116: “negative event for financial markets”; with a benefic aspect, “very volatile and both side movement”. Past windows 2000–2026, "
         "each market in its own exchange time; a bearish call is right when the market fell more than 0.5% over the scored horizon.</p>"
         "<p class='s'><b>Every sky event of January 2027, backtested week by week</b>, is in the 2027 calendar: "
         "<a href='calendar_2027_NY_master.html#dd2027'>calendar_2027_NY_master.html → Deep dive: January 2027</a> "
         "(and <a href='calendar_2027_NY_master.html#dd202702'>February 2027</a>).</p>"]
    for mk, m in j["markets"].items():
        o.append(f"<h3>{E(m['name'])}</h3><div class='wrap'><table><thead><tr><th>Window</th><th>Hemmed by</th><th>Mercury</th><th>Benefic aspect</th><th>Sessions</th></tr></thead><tbody>")
        for w in m["jan"]:
            ss = [dt.date.fromisoformat(x) if isinstance(x, str) else x for x in w["sessions"]]
            a = dt.datetime.fromisoformat(w["start_local"]) if isinstance(w["start_local"], str) else w["start_local"]
            b = dt.datetime.fromisoformat(w["end_local"]) if isinstance(w["end_local"], str) else w["end_local"]
            o.append(f"<tr><td class='n'>{a:%a %d %b %H:%M} → {b:%a %d %b %H:%M} {w['tz']}</td><td>{E(w['pair'])}</td><td>{w['sign']}{', combust' if w['combust'] else ''}</td>"
                     f"<td>{E(', '.join(w['benefic']) or 'none')}</td><td class='s'>{len(ss)}: {ss[0]:%d %b}{' – ' + format(ss[-1], '%d %b') if len(ss) > 1 else ''}"
                     f"{'; ' + E('; '.join(w['holidays'])) if w['holidays'] else ''}</td></tr>")
        o.append("</tbody></table></div><div class='wrap'><table><thead><tr><th>Past windows</th><th class='n'>Windows</th><th class='n'>Bearish call right</th><th class='n'>Normal</th><th class='n'>p</th></tr></thead><tbody>")
        for k, v in m["groups"].items():  # green: above normal with p < 0.10; red: below normal
            if not (k.startswith(("All", "Sun is", "A benefic", "No benefic", "Like"))):
                continue
            ok = v["hit_rate"] is not None and v["base_rate"] is not None
            cls = "t-up" if ok and v["hit_rate"] > v["base_rate"] and (v["p_value"] or 1) < 0.10 else "t-dn" if ok and v["hit_rate"] < v["base_rate"] else ""
            o.append(f"<tr><td>{'<b>' if k.startswith('Like') else ''}{E(k)}{'</b>' if k.startswith('Like') else ''}</td><td class='n'>{v['windows']}</td>"
                     f"<td class='n {cls}'>{v['hit_rate']}%</td><td class='n'>{v['base_rate']}%</td><td class='n'>{v['p_value']}</td></tr>")
        tb = "; ".join(f"{t['frm'][5:]}–{t['to'][5:]} {t['sig']} {t['st']}" for t in m["table"])
        o.append(f"</tbody></table></div><p class='s'>Our {E(m['name'])} table in January: {E(tb)}.</p>")
    o.append("<div class='callout'><b>Reading:</b> on the S&amp;P, Mercury Paap Kartari has no edge at all (41% vs 39% over 2000–2026), and the windows like January's are at or below normal. "
             "On the Sensex the rule works overall (48% vs 41%, p 0.027), but mostly when no benefic aspects Mercury; in January Jupiter aspects Mercury in both windows, and the "
             "past windows like 1–15 Jan were right 42% vs 41%. The 25 Jan Sensex match (63% vs 43%) was picked from about 13 groups and is not reliable. "
             "Both of our market tables are bearish all January for other reasons (Venus–Uranus opposition, Mercury–Rahu conjunction).</div>")
    return "".join(o)


GJC_KEYS = ("Jupiter with Rahu or Ketu", "Jupiter–Saturn trine (5/9)", "Jupiter–Saturn opposite (7)", "Saturn aspects Jupiter", "Jupiter hemmed by malefics (12th and 2nd)",
            "Malefic vedha on Jupiter")


DDM = (("spx", "S&P"), ("sensex", "Sensex"), ("gold", "Gold"), ("silver", "Silver"))


def _dd_cell(st):
    h1, h5, bg = st["h1"], st["h5"], st["big"]
    if h1["up_pct"] is None:
        return "<td class='s'>–</td>"
    flag = " class='t-up'" if (h5["p2"] or 1) < 0.05 and h5["up_pct"] > h5["base"] else " class='t-dn'" if (h5["p2"] or 1) < 0.05 else ""
    f1 = " ⚑" if (h1["p2"] or 1) < 0.05 else ""
    five = f"{h5['up_pct']}% vs {h5['base']}%" if h5["up_pct"] is not None else "no decisive outcomes"
    big = f"{bg['pct']}%" if bg["pct"] is not None else "unavailable"
    return (f"<td class='s'>next: {h1['up_pct']}% up vs {h1['base']}%{f1}<br><span{flag}>5 sessions: {five}</span>"
            f"<br>big day {big} (10% normal)</td>")


def dd_day(dd, date):
    day = next((d for d in dd["days"] if d["date"] == date), None)
    if not day or not day["events"]:
        return ""
    rows = []
    for e in day["events"]:
        c = dd["classes"][e["key"]]
        rows.append(f"<tr><td class='n'>{E(e['et'])}</td><td>{E(c['label'])}<div class='s'>{c['n_hist']} times since 2000</div></td>"
                    + "".join(_dd_cell(c["stats"][k]) for k, _ in DDM) + "</tr>")
    return (f"<details class='sub'><summary>Deep dive: every sky event today backtested ({len(day['events'])})</summary>"
            "<p class='s'>Each event's class scored on every occurrence 20 Nov 2000 – 20 Nov 2026 (§6 timing). There is no stated direction, so the test is two-sided. "
            "⚑ = next-session p &lt; 0.05; coloured = 5-session p &lt; 0.05. None passes the correction across the week.</p><div class='wrap'><table><thead><tr><th>ET</th><th>Event</th>"
            + "".join(f"<th>{n}</th>" for _, n in DDM) + f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div></details>")


NOV_LAYERS = [
    ("Signal table", "Table label (any strength)"), ("Signal table: Low labels", "… Low labels"), ("Signal table: Moderate labels", "… Moderate labels"),
    ("Signal table: High labels", "… High labels"), ("Combined probability, all layers", "Combined model, all layers"),
    ("Combined probability, kept layers", "Combined model, kept layers"), ("Combined probability, all layers: up calls", "… its up calls"),
    ("Combined probability, all layers: down calls", "… its down calls"), ("Model v1.0 (Ch.41 + Shadbala)", "Model v1.0 (gold)"),
    ("Supported catalogue rules (net bullish - bearish)", "Catalogue rules with a supported record (net)"), ("Calendar-layer verdicts (net)", "2026 calendar-layer verdicts (net)"),
    ("USA gochara", "USA gochara"), ("NYSE gochara", "NYSE gochara"), ("USA Chandra bala", "USA Chandra bala"), ("NYSE Chandra bala", "NYSE Chandra bala"),
    ("USA Tara bala", "USA Tara bala"), ("NYSE Tara bala", "NYSE Tara bala"), ("Solar return: generated day call", "Solar return: day call (generated)"),
    ("Solar return: day-by-day forecasts", "Solar return: its own day forecasts"), ("Solar return: month view (bearish)", "Solar return: month view (bearish)"),
    ("Solar return: Jupiter sextile Venus (bullish)", "Solar return: Jupiter sextile Venus (bullish)"), ("Solar return: Sun square Mars (bearish)", "Solar return: Sun square Mars (bearish)"),
    ("Mars-Jupiter-node lead (bearish)", "Mars–Jupiter–node lead (bearish)")]


def _vs(j, digits=0):
    if not j or not j.get("n"):
        return "–"
    return f"{j['hit']:.{digits}f}% vs {j['exp']:.{digits}f}%" + (f" (p {j['p']})" if j.get("p") is not None else "")


def nov_cell(r):
    if not r or not (r["d1"]["calls"] or r["d5"]["calls"]):
        return "<td class='n s'>–</td>"
    a, b = r["d1"], r["d5"]
    cls = ("ok" if a["edge"] > 0 else "bad") if a["n"] and a["p"] is not None and a["p"] < 0.05 else ""
    head = f"{a['right']} ✓ {a['wrong']} ✗" + (f" · {a['flat']} small" if a["flat"] else "")
    five = f"5 sessions: {b['right']} ✓ {b['wrong']} ✗" if b["calls"] else ""
    vs = f"{a['hit']:.0f}% vs {a['exp']:.0f}% by chance" if a["n"] else "no move of 0.5% or more"
    return f"<td class='n'><span class='{cls}'><b>{head}</b></span><div class='s'>{vs}</div><div class='s'>{five}</div></td>"


def bigclean_html(bc):
    """The clean walk-forward test of the big-day volatility factors (tools/bigday_clean_test.py)."""
    if not bc:
        return ""
    m = bc["markets"]
    sp, sx = m["spx"], m["sensex"]
    cx = sx.get("cross_from_spx") or {}

    def t_(r):
        return (f"{r['obs']} vs {r['exp']} expected (×{r['lift']}, p {r['p']})" if r.get("lift") is not None else "–")
    o = ["<h3 id='bigclean'>Clean test of the big-day volatility factors</h3>",
         "<div class='callout'>The volatility factors (more ±2% days, no direction) were chosen on all of 2000–2026, so their good record after 2013 was partly in sample. "
         "Here the same choice (q &lt; 0.10 over every factor, more big days in both halves, still p &lt; 0.01 without the 2008–09 crash) was made on <b>20 Nov 2000 – 19 Nov 2013 only</b>, "
         f"and the factors it picked were scored on <b>20 Nov 2013 – 31 Oct 2026</b>, against the number of big days expected from each year's own rate. "
         f"<b>S&amp;P:</b> it picks {E(' and '.join(sp['clean_short']))}; after 2013 they marked {t_(sp['test'])}; without Feb–May 2020 ×{sp['test_no2020']['lift']} (p {sp['test_no2020']['p']}). "
         f"The result leans on 2025 (April's sell-off came during Venus retrograde): without 2025 ×{sp['loyo']['worst']['lift']} (p {sp['loyo']['worst']['p']}). "
         f"<b>Sensex:</b> nothing is picked by 2013, so its own factors have no clean test; but the S&amp;P's two factors, never fitted to the Sensex, marked {t_(cx.get('test', {}))} "
         f"on the Sensex after 2013 (Venus retrograde alone ×{next((e['lift'] for e in cx.get('each', []) if 'Venus retrograde' in e['factor']), '–')}), and no single year carries it. "
         f"<b>Gold and silver:</b> the factor picked by 2013 did not hold (gold ×{m['gold']['test']['lift']}, silver ×{m['silver']['test']['lift']}). "
         "Looser choices (q &lt; 0.20, or every lead with p &lt; 0.05) add factors that dilute it to chance, so the finding rests on these two factors.</div>",
         "<div class='wrap'><table><thead><tr><th>Market</th><th>Chosen on 2000–2013</th><th class='n'>Big days 2013–2026 on factor days</th><th class='n'>Without Feb–May 2020</th>"
         "<th class='n'>Plain rate: factor days vs others</th><th>Verdict</th></tr></thead><tbody>"]
    for mk in ("spx", "sensex", "gold", "silver"):
        r = m[mk]
        o.append(f"<tr><td>{NAME[mk]}</td><td class='s'>{E(', '.join(r['clean_short']) or 'nothing')}</td><td class='n'>{t_(r['test'])}</td><td class='n'>{t_(r['test_no2020'])}</td>"
                 f"<td class='n'>{(str(r['test']['rate_on']) + '% vs ' + str(r['test']['rate_off']) + '%') if r['test']['rate_on'] is not None else '–'}</td>"
                 f"<td class='{'ok' if r['verdict'] == 'holds out of sample' else 's'}'>{E(r['verdict'])}</td></tr>")
    if cx:
        o.append(f"<tr><td>BSE Sensex, with the S&amp;P's picks</td><td class='s'>{E(', '.join(sp['clean_short']))}</td><td class='n'>{t_(cx['test'])}</td><td class='n'>{t_(cx['test_no2020'])}</td>"
                 f"<td class='n'>{cx['test']['rate_on']}% vs {cx['test']['rate_off']}%</td><td class='{'ok' if (cx['test']['p'] or 1) < 0.05 else 's'}'>"
                 f"{'holds out of sample' if (cx['test']['p'] or 1) < 0.05 else 'does not hold'}</td></tr>")
    o.append("</tbody></table></div><p class='s'>Expected counts use each calendar year's own big-day rate, as the published factor test does; the plain rates do not, which is why they differ. "
             "The published sets, which the same choice on all of 2000–2026 reproduces exactly: S&amp;P " + E(", ".join(sp["full_short"])) + "; Sensex " + E(", ".join(sx["full_short"]))
             + ". Only the factors named above have passed a clean test; the rest are marked “in sample only” in the calendars.</p>")
    return "".join(o)


def nov_html(sr):
    nov = sr.get("nov")
    if not nov:
        return ""
    t = nov["tuning"]
    by = {(r["layer"], r["market"]): r for r in nov["rows"]}
    main_rows = [r for r in nov["rows"] if r["fd"] and not r["layer"].startswith("Combined lean")]
    P = sum(r["d1"]["right"] for r in main_rows)
    F = sum(r["d1"]["wrong"] for r in main_rows)
    S = sum(r["d1"]["flat"] for r in main_rows)
    n = P + F
    exp = sum(r["d1"]["n"] * r["d1"]["exp"] for r in main_rows if r["d1"]["n"]) / n if n else 0
    mo = nov["month"]
    o = ["<h2 id='nov'>November 2026 review: what passed, what failed, what changes</h2>",
         f"<div class='callout'><b>Every call the calendar made for 1–{dt.date.fromisoformat(nov['last']):%d} Nov, scored against the markets.</b> A call <b>passes</b> when the market moved its way "
         "by 0.5% or more and <b>fails</b> when it moved the other way by 0.5% or more; smaller moves are too small to count (§6). “By chance” is what calls with the same up/down mix would score, "
         "given how often that market rose in November. The combined model was fitted on data before 1 Nov, so November is a retrospective replay with a prior fit cutoff."
         f"<br><b>All main layers together: {P} passed, {F} failed ({round(P / n * 100) if n else 0}%), {S} too small; by chance {exp:.0f}%.</b> "
         "The layers overlap. This historical comparison cannot establish prospective accuracy.</div>",
         "<div class='wrap'><table><thead><tr><th>Market</th><th class='n'>November</th><th class='n'>Sessions up / down</th><th class='n'>Moves under 0.5%</th><th class='n'>Big days</th></tr></thead><tbody>"]
    for mk in MKS:
        m = mo[mk]
        o.append(f"<tr><td>{NAME[mk]}</td><td class='n {'t-up' if m['change'] > 0 else 't-dn'}'>{m['change']:+.2f}%</td><td class='n'>{m['up']} / {m['down']}</td><td class='n'>{m['small']}</td><td class='n'>{m['big']}</td></tr>")
    o.append("</tbody></table></div>" + (f"<p class='s'>{E('; '.join(nov['marked']))}</p>" if nov["marked"] else ""))
    # scorecard
    o.append("<h3>Pass and fail, layer by layer (that day; 5 sessions underneath)</h3><div class='wrap'><table><thead><tr><th>Layer</th>"
             + "".join(f"<th class='n'>{NAME[mk]}</th>" for mk in MKS) + "</tr></thead><tbody>")
    for key, label in NOV_LAYERS:
        if not any(by.get((key, mk)) for mk in MKS):
            continue
        o.append(f"<tr><td>{E(label)}</td>" + "".join(nov_cell(by.get((key, mk))) for mk in MKS) + "</tr>")
    lv = nov["leans"]
    o.append("<tr><td>Deep-dive leans (nominal p &lt; 0.05 on history to 31 Oct)</td>" + "".join(
        f"<td class='n'><b>{lv[mk]['right']} ✓ {lv[mk]['wrong']} ✗</b><div class='s'>{_vs(lv[mk]).split(' (')[0]} by chance</div></td>" if lv.get(mk) and lv[mk]["n"] else "<td class='n s'>–</td>" for mk in MKS) + "</tr>")
    chk = nov["check_fd"]
    o.append(f"</tbody></table></div><p class='s'>Green / red: p &lt; 0.05 against chance (none in November). Recount check: {chk['matched']} of {chk['of']} layer counts equal the existing "
             "day-by-day scorer's. The 5-session figures overlap from day to day, so they are not independent.</p>")
    # where it failed
    sp = nov["spans"]
    o.append("<h3>November outcomes</h3><ul>")
    sl = by.get(("Signal table: Low labels", "spx"), {}).get("d1", {})
    o.append(f"<li><b>Low labels</b> on the S&amp;P ({sl.get('right', 0)} passed, {sl.get('wrong', 0)} failed).</li>")
    ms = by.get(("Combined probability, all layers", "spx"), {}).get("d1", {})
    o.append(f"<li><b>Combined model on the S&amp;P</b> ({ms.get('right', 0)} passed, {ms.get('wrong', 0)} failed).</li>")
    g, sv = by.get(("Signal table", "gold"), {}).get("d1", {}), by.get(("Signal table", "silver"), {}).get("d1", {})
    v1 = by.get(("Model v1.0 (Ch.41 + Shadbala)", "gold"), {}).get("d1", {})
    o.append(f"<li><b>Metals:</b> monthly change in gold {mo['gold']['change']:+.1f}% and silver {mo['silver']['change']:+.1f}%: gold labels {g.get('right', 0)} passed / {g.get('wrong', 0)} failed, "
             f"silver {sv.get('right', 0)} / {sv.get('wrong', 0)}; Model v1.0 (gold) {v1.get('right', 0)} / {v1.get('wrong', 0)}.</li>")
    bg = nov["bigs"]
    nb = sum(len(bg[mk]["big_days"]) for mk in MKS)
    fl = sum(b_["warned"] for mk in MKS for b_ in bg[mk]["big_days"])
    o.append(f"<li><b>Big days:</b> {nb} across the four markets; the model flagged {fl} of them (" + ", ".join(f"{SHORT[mk]} {sum(b_['warned'] for b_ in bg[mk]['big_days'])} of {len(bg[mk]['big_days'])}" for mk in MKS)
             + "). On volatility-factor days: " + ", ".join(f"{SHORT[mk]} {sum(b_['vol'] for b_ in bg[mk]['big_days'])} of {len(bg[mk]['big_days'])}" for mk in ("spx", "sensex"))
             + f". Gold's big-move watch caught {bg['gold']['watch_big']} of {bg['gold']['watch_days']} watch days; over the long run it has no proven lift.</li>")
    o.append(f"<li><b>Deep-dive leans:</b> {lv['all']['right']} of {lv['all']['n']} right ({lv['all']['hit']:.0f}% vs {lv['all']['exp']:.0f}% by chance); silver {lv['silver']['right']} of {lv['silver']['n']}.</li></ul>")
    o.append("<details class='sub'><summary>Every table rule's November span</summary><div class='wrap'><table><thead><tr><th>Rule</th><th>Market</th><th class='n'>Span</th><th class='n'>Move</th><th>Result</th></tr></thead><tbody>"
             + "".join(f"<tr><td>{E(x['rule'])} <span class='s'>({E(x['tone'])})</span></td><td>{SHORT[x['market']]}</td><td class='n'>{dt.date.fromisoformat(x['frm']):%d %b} – {dt.date.fromisoformat(x['to']):%d %b}</td>"
                       f"<td class='n'>{x['ret']:+.2f}%</td><td class='{'ok' if x['result'] == 'passed' else 'bad' if x['result'] == 'failed' else 's'}'>{E(x['result'])}</td></tr>" for x in sp)
             + "</tbody></table></div><p class='s'>Scored as the table's records are: from the last close before the span to its last day.</p></details>")
    o.append("<details class='sub'><summary>The rules behind the labels, passed and failed</summary><div class='wrap'><table><thead><tr><th>Market</th><th>Behind the label</th><th>Call</th>"
             "<th class='n'>Passed</th><th class='n'>Failed</th><th class='n'>Too small</th></tr></thead><tbody>"
             + "".join(f"<tr><td>{SHORT[r['market']]}</td><td>{E(r['reason'])}</td><td>{E(r['call'])}</td><td class='n'>{r['passed']}</td><td class='n'>{r['failed']}</td><td class='n'>{r['small']}</td></tr>" for r in nov["reasons"])
             + "</tbody></table></div></details>")
    for mk in MKS:
        w = nov["wrong"].get(mk, [])
        if w:
            o.append(f"<details class='sub'><summary>{NAME[mk]}: every failed label and model call ({len(w)})</summary><div class='wrap'><table><thead><tr><th class='n'>Day</th><th>Layer</th><th>Call</th><th class='n'>Move</th><th>Why</th></tr></thead><tbody>"
                     + "".join(f"<tr><td class='n'>{E(x['weekday'][:3])} {dt.date.fromisoformat(x['date']):%d %b}</td><td>{E(x['layer'])}</td><td>{E(x['call'])}</td><td class='n'>{x['move']:+.2f}%</td><td class='s'>{E(x['why'] or '')}</td></tr>" for x in w)
                     + "</tbody></table></div></details>")
    o.append(f"<details class='sub'><summary>Deep-dive leans, one by one ({len(nov['lean_list'])})</summary><div class='wrap'><table><thead><tr><th class='n'>Day</th><th>Event</th><th>Market</th><th>Lean</th><th>History to 31 Oct</th><th class='n'>Move</th><th>Result</th></tr></thead><tbody>"
             + "".join(f"<tr><td class='n'>{dt.date.fromisoformat(x['date']):%d %b}</td><td>{E(x['event'])}</td><td>{SHORT[x['market']]}</td><td>{E(x['lean'])}, {E(x['horizon'])}</td><td class='s'>{E(x['hist'])}</td>"
                       f"<td class='n'>{x['move']:+.2f}%</td><td class='{'ok' if x['result'] == 'passed' else 'bad' if x['result'] == 'failed' else 's'}'>{E(x['result'])}</td></tr>" for x in nov["lean_list"])
             + "</tbody></table></div></details>")
    # tuning
    o.append("<h3>What changes, and the long-run evidence for it</h3><p class='s'>Each change was tested on the long records (2000–2026; walk-forward 2013–2026 where one exists) "
             "and on 24 Sep – 27 Nov, never on November alone. Nothing here adds a rule; it changes how far the existing calls are trusted.</p>")
    for r in nov["recommendations"]:
        st = (chip("now in " + r.get("where", "the calendars"), "up") + (f" <span class='s'>({E(r['where_note'])})</span>" if r.get("where_note") else "")) if r["applied"] else chip("information", "nt")
        o.append(f"<div class='callout'><b>{E(r['title'])}</b> {st}<div class='s'><b>Evidence:</b> {E(r['evidence'])}</div>"
                 + (f"<div class='s'><b>November:</b> {E(r['november'])}</div>" if r.get("november") else "") + "</div>")
    # out of sample table
    CL = {"spx": "Model call (2+ points from normal), all layers",
          "sensex": "Model call (2+ points from normal), all layers",
          "gold": "Model call (2+ points from normal), all layers", "silver": "Model call (2+ points from normal), all layers"}
    o.append("<h3>Retrospective validation, 2013–2026: right vs chance, every day</h3><div class='wrap'><table><thead><tr><th>Market</th><th class='n'>Low labels</th><th class='n'>Moderate or High</th>"
             "<th class='n'>All labels</th><th class='n'>Combined model</th><th class='n'>Big days on flagged days vs others</th></tr></thead><tbody>")
    for mk in MKS:
        L = (t["labels"][mk].get("walk_forward") or t["labels"][mk])["rows"]
        b_ = t["big"][mk]
        bigc = f"{b_['warned_pct']}% vs {b_['other_pct']}% (p {b_['p']})" if b_["warned"] else "never flags"
        o.append(f"<tr><td>{NAME[mk]}</td><td class='n'>{_vs(L['Low|d1'], 1)}</td><td class='n'>{_vs(L['Moderate or High|d1'], 1)}</td><td class='n'>{_vs(L['Any strength|d1'], 1)}</td>"
                 f"<td class='n'>{_vs(t['model'][mk]['rows'][CL[mk]], 1)}</td><td class='n'>{bigc}</td></tr>")
    v1 = t["model_v1"]["all"]
    o.append(f"</tbody></table></div><p class='s'>S&amp;P and Sensex labels: rules picked on their 2000–2013 records only ({E(', '.join(t['labels']['spx']['walk_forward']['rules']))}), "
             "then every day 2013–2026 scored. Metals inputs frozen before 2007. Combined model fitted from 2007 "
             f"(index tables excluded). Model v1.0 (gold, a source model) over 2000–2026: {_vs(v1, 1)}. "
             "Chance is what calls with the same up/down mix would score, from each year's share of up days. With the table's own rules chosen on all of 2000–2026, the S&amp;P "
             f"labels look better ({_vs(t['labels']['spx']['rows']['Any strength|d1'], 1)}), but that is the selection, not an edge.</p>")
    o.append("<details class='sub'><summary>Each S&amp;P / Sensex table rule as a day-by-day call, 2000–2026</summary><div class='wrap'><table><thead><tr><th>Rule</th><th>Market</th><th>Published record (per span)</th>"
             "<th class='n'>Every day</th><th class='n'>q</th><th class='n'>2000–2012</th><th class='n'>2013–2026</th></tr></thead><tbody>"
             + "".join(f"<tr><td>{E(r['rule'])} <span class='s'>({E(r['tone'])}, {E(r['strength'])})</span></td><td>{SHORT[r['market']]}</td><td class='s'>{E(r['record'] or '–')}</td>"
                       f"<td class='n'>{_vs(r['day'], 1)}</td><td class='n'>{r['q']}</td><td class='n'>{_vs(r['first_half'], 1).split(' (')[0]}</td><td class='n'>{_vs(r['second_half'], 1).split(' (')[0]}</td></tr>" for r in t["rules_per_day"])
             + "</tbody></table></div><p class='s'>These rules were chosen on 2000–2026, so this is in sample; even so, only one of the 20 rule-and-market tests passes the correction.</p></details>")
    o.append(bigclean_html(sr.get("bigclean")))
    w = t["window"]
    names = list(next(iter(w.values()))["rows"])
    o.append("<details class='sub'><summary>The same changes on 24 Sep – 27 Nov</summary><div class='wrap'><table><thead><tr><th>Rule</th>"
             + "".join(f"<th class='n'>{NAME[mk]} <span class='s'>(up {w[mk]['up_share']}%)</span></th>" for mk in MKS) + "</tr></thead><tbody>"
             + "".join(f"<tr><td>{E(nm)}</td>" + "".join(f"<td class='n'>{w[mk]['rows'][nm]['right']} of {w[mk]['rows'][nm]['n']}<div class='s'>{_vs(w[mk]['rows'][nm]).split(' (')[0]}</div></td>" if w[mk]["rows"][nm]["n"] else "<td class='n s'>–</td>" for mk in MKS) + "</tr>" for nm in names)
             + "</tbody></table></div><p class='s'>Too short to prove anything either way; nothing here passes p &lt; 0.05.</p></details>")
    # November deep dive
    dds = sr.get("dds_nov") or []
    if dds:
        n_ = sum(d["n_cells"] for d in dds)
        sig = sum(len(d["significant"]) for d in dds)
        nom = sum(len(d["nominal"]) for d in dds)
        big = sum(len(d["big_significant"]) for d in dds)
        ck = [c for d in dds for c in d["checks"]]
        weeks = "".join(f"<a href='#dd{d['start'][5:7]}{d['start'][8:]}'>{d['start'][8:]}–{d['end'][8:]} Nov</a> " for d in dds)
        o.append(f"<h3 id='ddnov'>November deep dive: every sky event backtested, week by week</h3><p class='s'>Weeks: {weeks}</p>"
                 f"<div class='callout'>History ends 31 Oct 2026, so no November event scores itself. <b>{n_} tests: {sig} pass the correction</b>, {nom} have a nominal p &lt; 0.05 "
                 f"(about {round(n_ * 0.05)} expected by chance); big days: {big} pass. <b>Double-checked:</b> {sum(c['ok'] for c in ck)} of {len(ck)} checks pass, and 10 sample results recounted "
                 "from raw prices with separate code all match.</div>")
        for dd in dds:
            o.append(dd_html(dd, nov.get("moves")))
    return "".join(o)


def dd_intro(dds):
    n = sum(d["n_cells"] for d in dds)
    sig = sum(len(d["significant"]) for d in dds)
    nom = sum(len(d["nominal"]) for d in dds)
    big = sum(len(d["big_significant"]) for d in dds)
    chk = [c for d in dds for c in d["checks"]]
    weeks = "".join(f"<a href='#dd{d['start'][5:7]}{d['start'][8:]}'>{d['start'][8:]}–{d['end'][8:]} Dec</a> " for d in dds)
    return (f"<h2 id='dd'>Deep dive, week by week to 31 Dec</h2><p class='s'>Weeks: {weeks}</p>"
            f"<div class='callout'><b>Every sky event from 1 to 31 Dec backtested.</b> Each event of each week (exact aspects, sign and nakshatra entries, stations, combustion, "
            "the Moon's perigee and apogee, tithi, yoga, Bhadra, lunations) was turned into its event class and scored on every occurrence since 2000 on the S&amp;P 500, Sensex, gold and silver, "
            f"over the next session and over 5 sessions, two-sided, with big days, using Benjamini–Hochberg correction within each week. <b>{n} tests: {sig} pass the correction</b>, and {nom} have a nominal "
            f"p &lt; 0.05, against about {round(n * 0.05)} expected by chance. Big days: {big} pass. <b>The sky events of December carry no measurable direction or big-day signal.</b> "
            "The labels, the model and the rules with a supported record (below and in each day) are what is left.<br>"
            f"<b>Double-checked:</b> {sum(c['ok'] for c in chk)} of {len(chk)} checks pass. Every event time was re-derived from the ephemeris, the occurrence counts were checked against "
            "the expected frequencies, one result per week was recounted from raw prices with separate code, and every sky event was confirmed as classified. "
            "Five sample results were also recomputed independently: all match.<br>"
            "<b>2027:</b> the same weekly deep dive for " + _month_links() + " is in the 2027 calendar "
            "(calendar_2027_NY_master.html); each month opens with an update after the November review (every call with its out-of-sample evidence; the calls frozen "
            "for scoring)." + "".join(f" {m}: {E(t)}" for m, t in _month_lines()) + "</div>")


def _months_2027():
    """2027 months with a weekly deep dive (deep_dive_2027-MM-*), in order."""
    return sorted({int(f.name[15:17]) for f in OUT.glob("deep_dive_2027-*_ET.json")})


def _month_links():
    names = [f"<a href='calendar_2027_NY_master.html#{'dd2027' if m == 1 else f'dd2027{m:02d}'}'>{dt.date(2027, m, 1):%B} 2027</a>" for m in _months_2027()]
    return ", ".join(names[:-1]) + (" and " if len(names) > 1 else "") + names[-1] if names else "2027"


def _month_lines():
    out = []
    for m in _months_2027():
        f = OUT / (f"{dt.date(2027, m, 1):%B}".lower() + "_2027_outlook_ET.json")
        if m > 1 and f.exists():
            out.append((f"{dt.date(2027, m, 1):%B}", json.load(open(f))["headline"].split(" When ")[0].split(" Out of sample")[0]))
    return out


def dd_html(dd, moves=None):
    """One week of the deep dive; with moves ({market: {date: {r1}}}) each label also shows what the market did (✓ / ✗ at 0.5%)."""
    from datetime import date as _d
    a, b = _d.fromisoformat(dd["start"]), _d.fromisoformat(dd["end"])
    nom = "; ".join(f"{x['label']} ({x['market']}, {'next session' if x['horizon'] == 'h1' else '5 sessions'}: {x['up_pct']}% up vs {x['base']}%, p {x['p2']}, q {x.get('q')})" for x in dd["nominal"]) or "none"
    o = [f"<h3 id='dd{a:%m%d}'>Week {a:%a %d %b} – {b:%a %d %b %Y}</h3>",
         f"<div class='callout'><b>Every sky event of the week backtested.</b> {len(dd['classes'])} event classes (exact aspects, sign and nakshatra entries, stations, combustion, tithi, yoga, Bhadra, lunations) "
         f"were each scored on every occurrence since 2000 on the S&amp;P 500, Sensex, gold and silver: {dd['n_cells']} tests. "
         f"<b>{len(dd['significant'])} pass the Benjamini–Hochberg correction</b>, and {len(dd['nominal'])} have a nominal p &lt; 0.05. By chance alone about {round(dd['n_cells'] * 0.05)} would be expected, "
         f"so the week's events carry no measurable direction. Nominal ones: {E(nom)}. Big days: {len(dd['big_significant'])} classes pass.</div>",
         "<div class='wrap'><table><thead><tr><th>Day</th><th>Labels (table) and model: up that day / over 5 sessions vs normal" + (" → what the market did" if moves else "") + "</th>"
         "<th>Catalogue rules active (with a supported record)</th><th>Solar return</th><th>New sources</th></tr></thead><tbody>"]
    for d in dd["days"]:
        lab = []
        for k, nm in DDM:
            sg = d["signals"].get({"spx": "S&P 500", "sensex": "BSE Sensex", "gold": "Gold", "silver": "Silver"}[k], {})
            pr = d["prob"].get(k)
            if pr:
                txt = f"{nm}: {E((sg.get('sig', '') + ' ' + sg.get('st', '')).strip())} · {pr['all']['up1']:.0f}% / {pr['all']['up5']:.0f}% (normal {pr['base']['up1']:.0f}% / {pr['base']['up5']:.0f}%)"
                mv = (moves or {}).get(k, {}).get(d["date"])
                if mv:
                    c = 1 if sg.get("sig", "").startswith("Bullish") else -1 if sg.get("sig", "").startswith("Bearish") else 0
                    r = mv["r1"]
                    mark = "" if not c else " (too small)" if abs(r) < 0.5 else " ✓" if (r > 0) == (c > 0) else " ✗"
                    txt += f" → <b class='{'t-up' if r > 0 else 't-dn'}'>{r:+.2f}%</b>{mark}"
                lab.append(txt)
            else:
                lab.append(f"{nm}: closed")
        sup = []
        for k, nm in DDM:
            c = d["rules"].get(k, {})
            good = sum(v for st_, v in c.items() if st_ in ("Strongest", "Supported", "Consistent"))
            tot = sum(c.values())
            sup.append(f"{nm} {good} of {tot}")
        notable = "; ".join(d["notable"].get("spx", [])[:2])
        o.append(f"<tr><td class='n'>{E(d['weekday'])} {E(d['date'][5:])}</td><td class='s'>{'<br>'.join(lab)}</td>"
                 f"<td class='s'>{E(', '.join(sup))}<br><span class='mut'>{E(notable)}</span></td><td class='s'>{E('; '.join(d['solar_return']['rules']) or 'month reading')}</td>"
                 f"<td class='s'>{E('; '.join(d['new_sources'][:3]))}</td></tr>")
    o.append("</tbody></table></div>")
    return "".join(o)


def ns_on(sr, d):
    """New-source items (BS Iyer, Tajika Nilakanthi, Hayanaratna) active on day d, ET."""
    out = []
    for i in sr["nsl"]["calendar"]["items"]:
        s_, e_ = dt.datetime.fromisoformat(i["start"]), dt.datetime.fromisoformat(i["end"])
        if i["kind"] == "instant":
            if s_.date() == d:
                out.append(dict(when=f"{s_:%H:%M} ET", text=i["text"], rule=i["rule"], verdict=i["verdict"]))
        elif s_.date() <= d <= e_.date():
            edge = " (starts " + f"{s_:%H:%M}" + ")" if s_.date() == d and s_.time() != dt.time(0) else " (ends " + f"{e_:%H:%M}" + ")" if e_.date() == d else ""
            out.append(dict(when="all day" + edge, text=i["text"], rule=i["rule"], verdict=i["verdict"]))
    return out


def ns_html(sr):
    nst, nsl = sr["nst"], sr["nsl"]
    y, mons = nsl["calendar"]["year"], nsl["calendar"]["months"]
    n1 = sum(len(t["by"]) for k in ("step2", "step3", "step4") for t in nst[k]["tests"]) + sum(len(t["cmp"]) for t in nst["step5"])
    n2 = sum(len(t["by"]) for t in nsl["daily"]) + sum(len(t["cmp"]) for t in nsl["annual"])
    o = ["<h2 id='ns'>New sources: Brihat Samhita (Iyer), Tajika Nilakanthi, Hayanaratna</h2>",
         f"<p class='s'>Every computable rule from the three books added on 27 Nov 2026 was backtested: {n1} results in new_sources_test_ET.html and {n2} in new_sources_leftover_ET.html, "
         "using the §6 method with Benjamini–Hochberg correction. <b>None holds, so none of them feeds the signals or the probabilities.</b> They are shown here and in each day "
         "as information, each with its test result.</p>",
         "<div class='callout'><b>Worth knowing:</b><ul>"
         "<li><b>Brihat Samhita 42.6 with its eclipse condition:</b> 2026 qualifies (lunar eclipse of 28 Aug, Sun in sidereal Leo), so the stated sell window is 16 Dec 2026 – 14 Jan 2027. "
         f"But eclipse years did worse than other years: gold rose by mid-December in {nst['step1']['gold_1972']['eclipse years']['up5']} of {nst['step1']['gold_1972']['eclipse years']['n']} eclipse years, "
         f"against {nst['step1']['gold_1972']['other years']['up5']} of {nst['step1']['gold_1972']['other years']['n']} other years.</li>"
         f"<li><b>Lord of the year 2026–27</b> (Chaitra new moon {y['chaitra']}): {E(y['lord_of_year_us'])} by US time, {E(y['lord_of_year_india'])} by Indian time; both are 'good' lords. "
         "Watch list only: on the S&amp;P 1929–2026, years with good lords were up 76% vs 64% (p 0.047), but it weakens to p 0.10 with the Indian weekday.</li>"
         f"<li><b>NYSE annual chart</b> ({E(y['nyse_return'])}): the Tajika ruler of the year is {E(y['ruler'])} ({E(y['ruler_role'])}), strength {y['ruler_strength']} of 20, in house {y['ruler_house']}; "
         f"the muntha is in house {y['muntha_house']}. By the text that means a good year with the muntha in a weak house, but both rules test at chance.</li>"
         "<li><b>Eclipse rules</b> (eclipse in Libra or Sagittarius; eclipse in the lunar month Chaitra, 'dealers in gold suffer'): nominal p &lt; 0.05 on gold and silver only, from 9–20 cases. "
         "No such eclipse falls before 2028, so there is nothing to watch in this calendar.</li></ul></div>"]
    o.append("<h3>NYSE monthly charts in this period (Tajika, Model B)</h3><div class='wrap'><table><thead><tr><th>Month starts</th><th>Navamsha 2nd-house rule</th><th>Navamsha 11th-house rule</th>"
             "<th>Wealth / trade / business sahams</th><th>Sun's house</th></tr></thead><tbody>")
    for m in mons:
        sh = "; ".join(f"{k} {v[0] or 'no call'}" for k, v in m["sahams"].items() if k != "Fortune")
        o.append(f"<tr><td>{E(m['start'])}</td><td>{chip(m['t8a'][0] or 'no call', tone(m['t8a'][0] or ''))} <span class='s'>{E(m['t8a'][1])}</span></td>"
                 f"<td>{chip(m['t8b'][0] or 'no call', tone(m['t8b'][0] or ''))} <span class='s'>{E(m['t8b'][1])}</span></td><td class='s'>{E(sh)}</td><td class='n'>{m['sun_house']}</td></tr>")
    o.append("</tbody></table></div><p class='s'>All of these monthly rules test at chance on the S&amp;P 1928–2026 (best: trade saham 57% vs 53%, q 0.24).</p>")
    o.append("<h3>Dated items, 24 Nov – 31 Dec</h3><div class='wrap'><table><thead><tr><th>When (ET)</th><th>Item</th><th>Rule</th><th>Test result</th></tr></thead><tbody>")
    seen = set()
    for i in sorted(nsl["calendar"]["items"], key=lambda i: i["start"]):
        key = (i["start"][:16], i["text"])
        if key in seen:
            continue
        seen.add(key)
        s_, e_ = dt.datetime.fromisoformat(i["start"]), dt.datetime.fromisoformat(i["end"])
        when = f"{s_:%a %d %b %H:%M}" + ("" if i["kind"] == "instant" else f" – {e_:%a %d %b %H:%M}")
        o.append(f"<tr><td class='n'>{E(when)}</td><td>{E(i['text'])}</td><td>{E(i['rule'])}</td><td class='s'>{E(i['verdict'])}</td></tr>")
    o.append("</tbody></table></div>")
    return "".join(o)


def gjc_on(g, d):
    out = []
    for k in GJC_KEYS:
        for a_, b_ in g["spans"].get(k, []):
            if dt.date.fromisoformat(a_) <= d <= dt.date.fromisoformat(b_):
                out.append(k)
    return out


sr_jsg = []


def gjc_html(g):
    o = ["<h2 id='gjc'>Gold: Jupiter's afflictions in past crashes (your note)</h2>",
         "<p class='s'>The note: in the gold crashes of 1974, 1980, 2008, 2011, 2020, 2022 and 2026 Jupiter was in trine / mutual aspect / conjunction with Saturn, or with a node "
         "or Pluto, or hemmed by malefics, and under the Vedha of malefics. Checked with sidereal Lahiri positions; details in gold_jupiter_crash_ET.html.</p>",
         "<div class='wrap'><table><thead><tr><th>Year</th><th>Crash (peak → low within 12 months)</th><th>Jupiter / Saturn at the peak</th><th>Held during the fall</th></tr></thead><tbody>"]
    for c in g["claims"]:
        for e in c["episodes"]:
            a_ = e["at_peak"]
            dur = "; ".join(f"{k} {v}%" for k, v in e["during"].items() if k != "afflicted")
            o.append(f"<tr><td><b>{c['year']}</b><div class='s'>{E(c['claim'])}</div></td><td class='n'>{e['peak']} → {e['trough']} ({e['depth']}%)</td>"
                     f"<td>Jupiter {E(a_['Jupiter sign'])}, Saturn {E(a_['Saturn sign'])}</td><td class='s'>{E(dur)}</td></tr>")
    sp = g["spec"]
    o.append("</tbody></table></div><div class='wrap'><table><thead><tr><th>Condition (monthly gold 1972–2026)</th><th class='n'>Share of months</th><th class='n'>At crash peaks</th>"
             "<th class='n'>Next 6 months: on / off</th><th class='n'>Fell 10%+ in 6 months: on / off</th></tr></thead><tbody>")
    for k, v in sp.items():
        o.append(f"<tr><td>{E(k)}</td><td class='n'>{v['share']}%</td><td class='n'>{v['at_peaks']} of {v['peaks']}</td><td class='n'>{v['f6_on']:+.1f}% / {v['f6_off']:+.1f}%</td><td class='n'>{v['down6_on']}% / {v['down6_off']}%</td></tr>")
    sps = g["spans"]

    def lst(k):
        return "; ".join(f"{a_} – {b_}" for a_, b_ in sps.get(k, [])) or "none"
    o.append("</tbody></table></div><div class='callout'><b>Reading:</b> the positions are mostly right, with sidereal corrections: at the Jan 1980 peak Saturn was in Virgo "
             "(it returned to Leo with Jupiter and Rahu from about March 1980); at the Aug 2011 peak Saturn was in Virgo (Libra only from 15 Nov 2011); at the Jan 2026 peak Jupiter "
             "was retrograde in Gemini (in Cancer, trine Saturn, from June 2026). Malefic Vedha on Jupiter occurred at some point in every fall, but the fast Sun and Mars make that "
             "true in most stretches. Taken together, “Jupiter afflicted” holds in 69% of all months, so it cannot single out crashes; the Jupiter–Saturn trine was present at 3 of 8 "
             "crash peaks against 16% of months, a lead from a small sample. "
             f"<br><b>When the current one ends:</b> Jupiter with Ketu in Leo ends on 5 Dec 2026 (Ketu enters Cancer). The pattern returns when Jupiter goes back into Cancer: "
             f"Jupiter with Ketu {lst('Jupiter with Rahu or Ketu')}; Jupiter–Saturn trine {lst('Jupiter–Saturn trine (5/9)')}; malefic Vedha on Jupiter {lst('Malefic vedha on Jupiter')}; "
             f"all together {lst('afflicted and malefic vedha')}.</div>")
    o.append("<div class='callout'><b>Bottom and recovery watch (gold_turns_ET.html):</b> at gold's 24 bottoms since 1972, a Jupiter direct station within ±30 days (33% vs 15% of weeks) "
             "and Jupiter–Saturn within 10° of trine / opposition / conjunction (42% vs 20%) were the most common features; a Saturn direct station within ±30 days was next (29% vs 16%). "
             "For the current fall that points to two watch windows: <b>11 Nov 2026 – 10 Jan 2027</b> (Saturn stations direct 11 Dec at Pisces 13.7°) and <b>14 Mar – 13 May 2027</b> "
             "(Jupiter stations direct 13 Apr at Cancer 22.75°, with Ketu within 0.5°, Mars nearby and Saturn trine within 1.4°). The Jupiter–Saturn trine was equally common at peaks, "
             "and about 40 features were tested, so these are watch periods, not timing rules.</div>")
    jsg = sr_jsg[0] if sr_jsg else None
    if jsg:
        o.append("<h3>Gold turn watch: Jupiter–Saturn aspects and stations, 2026–2030</h3><div class='wrap'><table><thead><tr><th>Date (New York)</th><th>Event</th><th>Gold: likely</th>"
                 "<th>Past gold turns at this point</th></tr></thead><tbody>")
        for r in jsg["rows"]:
            cls = "up" if r["lean"].startswith("bottom") else "dn" if r["lean"].startswith("top") else "vo"
            o.append(f"<tr><td class='n'>{E(r['date'])}</td><td>{E(r['event'])}</td><td>{chip(r['lean'], cls)}</td><td class='s'>{r['basis'].get('bottom', 0)} bottoms, {r['basis'].get('peak', 0)} tops</td></tr>")
        o.append("</tbody></table></div><p class='s'>All Jupiter–Saturn dates you were given match our ephemeris to the minute (jupiter_saturn_gold_ET.html). A lean is shown only where past "
                 "gold turns at the same point split at least 2 to 1 with three or more turns; samples are small.</p>")
    return "".join(o)


def gp_html(g):
    o = ["<h2 id='gp'>Global Predictions (outside forecast)</h2>",
         "<p class='s'>A forecaster in a WhatsApp group you follow (shared 24 Nov 2026). Western-style degree aspects, so it is tracked as an outside forecast and not added "
         "to our rules. News quoted in the messages is not used. Full detail in global_predictions_ET.html.</p>",
         "<div class='wrap'><table><thead><tr><th>Period</th><th>Call</th><th>Status</th><th>S&amp;P so far</th></tr></thead><tbody>"]
    for f in g["forecasts"]:
        o.append(f"<tr><td class='n'>{E(f['period'])}</td><td>{E(f['text'])}</td><td><b>{E(f['score']['status'])}</b></td><td class='s'>{E(f['score']['detail'])}</td></tr>")
    o.append("</tbody></table></div><div class='wrap'><table><thead><tr><th>Astronomy claim</th><th>Check</th><th>Detail</th></tr></thead><tbody>")
    for a in g["astronomy"]:
        o.append(f"<tr><td>{E(a['claim'])}</td><td><b>{E(a['status'])}</b></td><td class='s'>{E(a['detail'])}</td></tr>")
    o.append("</tbody></table></div><div class='wrap'><table><thead><tr><th>Same configuration on the S&amp;P, 1928–2026</th><th class='n'>Days</th><th class='n'>Big days</th>"
             "<th class='n'>Sharp reversals</th></tr></thead><tbody>")
    for k, r in g["tests"].items():
        o.append(f"<tr><td>{E(k)}</td><td class='n'>{r['n']}</td><td class='n'>{r['big']} vs {r['exp_big']} (p {r['p_big']})</td><td class='n'>{r['rev']} vs {r['exp_rev']} (p {r.get('p_rev')})</td></tr>")
    o.append("</tbody></table></div><div class='callout'><b>Reading:</b> the astronomy is right except Venus–Mercury, which form no aspect in 30 Nov – 5 Dec (24–28° apart). "
             "Since 1928 the Full Moon near Uranus came with twice the usual number of sharp reversals (14 vs 6.5, p 0.007), but all of the excess is in 1977–2026 "
             "(none in 1928–1976) and big days were normal: a lead, not a rule. Sun opposite Uranus and Mars square Uranus showed no reliable effect. In the last 250 sessions "
             "a short window had a big day or a sharp reversal about 15% of the time, so “volatility” calls in the current market are often right by default.</div>")
    return "".join(o)


def gp_on(g, d):
    out = []
    for f in g["forecasts"]:
        if dt.date.fromisoformat(f["start"]) <= d <= dt.date.fromisoformat(f["end"]) + dt.timedelta(days=1) and f["kind"] != "fade":
            out.append(f)
    return out


# ------------------------------------------------------------------ FinAstrology11 yoga claim (tools/yoga_claim.py), an outside forecast
YC_CITY = {"spx": "New York", "sensex": "Mumbai"}


def yc_on(y, d):
    """The yoga claim's row for date d (November score or forward calls), or None."""
    if not y:
        return None
    k = str(d)
    return next((r for r in y["november"]["days"] + y["forward"]["calls"] if r["date"] == k), None)


def yc_result(c):
    if not c or "move" not in c:
        return ""
    if c["result"] == "–":
        return f"{c['move']:+.2f}%"
    return f"{c['move']:+.2f}% → {c['result']}" + (" (under 0.5%)" if c["result_rule"] == "too small" else "")


def yc_line(y, row):
    """One day's line in the day card's outside-forecast list."""
    bits = []
    for mk in ("spx", "sensex"):
        c = row.get(mk)
        if not c:
            continue
        if c.get("closed"):
            bits.append(f"{E(SHORT[mk])} closed ({E(c['closed'])})")
            continue
        res = yc_result(c)
        bits.append(f"{E(SHORT[mk])}: {E(c['yoga'])} at {YC_CITY[mk]} sunrise → {chip(c['call'], tone(c['call']))}" + (f" <span class='s'>{E(res)}</span>" if res else ""))
    L = y["long"]
    rec = (f"2000–2026: right {L['spx']['main']['all']['hit']}% (S&amp;P) and {L['sensex']['main']['all']['hit']}% (Sensex) of calls, chance "
           f"{L['spx']['main']['all']['chance']}% and {L['sensex']['main']['all']['chance']}%")
    return f"<b>FinAstrology11 yoga</b> (outside forecast): {'; '.join(bits)} <span class='s'>{rec} (<a href='#yoga'>details</a>)</span>"


def yc_all_html(am):
    """November 2026 with every day-call method, with and without the yoga claim (a what-if; the claim stays outside the rules)."""
    if not am or am.get("missing") or not am.get("markets"):
        return f"<p class='s'>All-methods comparison not available: {E((am or {}).get('missing', 'not computed'))}.</p>" if am else ""
    M = am["markets"]

    def cell(s):
        a, r = s["all"], s["rule"]
        if not a["n"]:
            return "<td class='n'>–</td>"
        return (f"<td class='n'>{a['right']}/{a['n']} = {a['hit']}% <span class='s'>(chance {a['chance']}%)</span>"
                f"<div class='s'>0.5%+ moves: {r['right']}/{r['n']} = {r['hit'] if r['hit'] is not None else '–'}% (chance {r['chance'] if r['chance'] is not None else '–'}%)</div></td>")
    rows = (("All our methods pooled (each method's call counted)", "pooled", "without", "pool"),
            ("… plus the yoga claim as one more method", "pooled", "with_yoga", "pool_y"),
            ("One call a day: all methods vote (ties make no call)", "vote", "without", "vote"),
            ("… with the yoga claim's vote added", "vote", "with_yoga", "vote_y"),
            ("Combined model, all layers (calls 2+ points from normal)", "model", "without", "model"),
            ("… with a yoga layer fitted like its other layers", "model", "with_yoga", "model_y"))
    o = [f"<h3>November 2026: all our methods, with the yoga claim added</h3><p class='s'>A what-if, sessions to {dt.date.fromisoformat(am['last']).day} {dt.date.fromisoformat(am['last']):%b}: the {len(am['layers'])} methods the calendar "
         "scores for day calls (signal table, combined model, supported catalogue rules, calendar layer and, on the S&amp;P, gochara, Chandra and Tara bala, Solar return "
         "and the Mars–Jupiter–node lead), as the November review pools them, with the yoga call added three ways. The claim stays outside the rules.</p>",
         "<div class='wrap'><table><thead><tr><th>November 2026, same day</th><th class='n'>S&amp;P</th><th class='n'>Sensex</th><th class='n'>Both</th></tr></thead><tbody>"]
    for lab, grp, var, bk in rows:
        o.append(f"<tr><td>{E(lab)}</td>{cell(M['spx'][grp][var])}{cell(M['sensex'][grp][var])}{cell(am['both'][bk])}</tr>")
    o.append("</tbody></table></div>")
    ch = []
    for mk in ("spx", "sensex"):
        for c in M[mk]["vote"]["changed"]:
            ch.append(f"{E(SHORT[mk])} vote {dt.date.fromisoformat(c['date']):%d %b}: {E(c['before'])} → {E(c['after'])} (yoga {E(c['yoga'])}; moved {c['move']:+.2f}%)")
        for c in M[mk]["model"]["changed"]:
            ch.append(f"{E(SHORT[mk])} model {dt.date.fromisoformat(c['date']):%d %b}: {c['p']}% → {c['p_yoga']}% (normal {c['base']}%), {E(c['before'])} → {E(c['after'])} "
                      f"(moved {c['move']:+.2f}%)")

    def lay(mk):
        L = M[mk]["model"]["layer"]
        st = L["states"]
        return (f"{E(SHORT[mk])}: bullish-yoga days rose {st['Bullish']['up']}% of {st['Bullish']['sessions']:,} sessions, bearish {st['Bearish']['up']}%, others "
                f"{st['no call']['up']}% (normal {L['base']}%), so the layer moves the chance of a rise by {st['Bullish']['shift']:+.1f}, {st['Bearish']['shift']:+.1f} and "
                f"{st['no call']['shift']:+.1f} points; walk-forward Brier {L['brier']['base']} → {L['brier']['with_yoga']} ({'kept, by a hair' if L['kept'] else 'not kept'})")
    o.append("<p class='s'>Calls the claim changed: " + ("; ".join(ch) or "none") + ". The yoga layer as the model fits it (" + E(M["spx"]["model"]["layer"]["fitted"])
             + "): " + "; ".join(lay(mk) for mk in ("spx", "sensex")) + "."
             + (" On both markets the claim's “bullish” yogas rose less often than usual, so the model would read them as slightly bearish."
                if all(M[mk]["model"]["layer"]["states"]["Bullish"]["up"] < M[mk]["model"]["layer"]["base"] for mk in ("spx", "sensex")) else "") + "</p>")
    return "".join(o)


def yc_html(y, b):
    L, N, F = y["long"], y["november"], y["forward"]
    cl = y["claim"]

    def call_cells(c):
        if not c:
            return "<td colspan='4' class='s'>closed</td>"
        if c.get("closed"):
            return f"<td colspan='4' class='s'>closed ({E(c['closed'])})</td>"
        res = c.get("result", "")
        if res and res != "–" and c.get("result_rule") == "too small":
            res += " · under 0.5%"
        mv = f"{c['move']:+.2f}%" if "move" in c else ""
        return (f"<td>{E(c['yoga'])}<div class='s'>{E(c['span'])}</div></td><td>{chip(c['call'], tone(c['call']))}</td><td class='n'>{mv}</td>"
                f"<td class='{'t-up' if c.get('result') == 'right' else 't-dn' if c.get('result') == 'wrong' else 's'}'>{E(res or '')}</td>")

    def sc(s, p=True):
        if not s or not s["n"]:
            return "<td class='n'>–</td><td class='n'>–</td>" + ("<td class='n'>–</td>" if p else "")
        return (f"<td class='n'>{s['right']}/{s['n']} = {s['hit']}%</td><td class='n'>{s['chance']}%</td>" + (f"<td class='n'>{s['p']}</td>" if p else ""))

    o = ["<h2 id='yoga'>FinAstrology11 yoga claim (outside forecast)</h2>",
         f"<p class='s'>An X post ({E(cl['handle'])}, {dt.date.fromisoformat(cl['posted']).day} {dt.date.fromisoformat(cl['posted']):%b %Y}, “{E(cl['note'].rstrip('.'))}”, about the {E(cl['market'])}): bullish yogas "
         f"{E(', '.join(cl['bullish']))}; bearish {E(', '.join(cl['bearish']))}; “accuracy {E(cl['accuracy'])}”. It names no source, so it is scored as an outside "
         "forecast and not added to our rules. A day's yoga is the one in force at local sunrise (New York for the S&amp;P, Mumbai for the Sensex, which stands in for the Nifty), "
         "as a panchang reads it; a call is that session's close against the previous close. Chance is the share of sessions that went the call's way in the same period, "
         "so calls are not credited with the market's trend. Shukla here is the 24th yoga, not Shula (9th).</p>",
         "<div class='callout'><ul>" + "".join(f"<li>{E(v)}</li>" for v in y["verdict"]) + "</ul></div>"]
    # November day by day
    o.append("<h3>November 2026, day by day</h3><div class='wrap'><table><thead><tr><th>Date</th><th>S&amp;P: yoga at New York sunrise</th><th>Call</th><th class='n'>Move</th>"
             "<th>Result</th><th>Sensex: yoga at Mumbai sunrise</th><th>Call</th><th class='n'>Move</th><th>Result</th></tr></thead><tbody>")
    for r in N["days"]:
        d = dt.date.fromisoformat(r["date"])
        o.append(f"<tr><td class='n'>{d:%a %d %b}</td>{call_cells(r.get('spx'))}{call_cells(r.get('sensex'))}</tr>")
    o.append("</tbody></table></div><div class='wrap'><table><thead><tr><th>November 2026</th><th class='n'>Every call: right</th><th class='n'>Chance</th><th class='n'>p</th>"
             "<th class='n'>Moves of 0.5%+: right</th><th class='n'>Chance</th><th class='n'>p</th></tr></thead><tbody>")
    for mk in ("spx", "sensex"):
        for lab, s in N["markets"][mk]["score"].items():
            o.append(f"<tr><td>{E(SHORT[mk])}, {E(lab)}</td>{sc(s['all'])}{sc(s['rule'])}</tr>")
    o.append(f"</tbody></table></div><p class='s'>Sessions with prices to {E(max(y['prices_to'].values()))}"
             + (f"; {E('; '.join(y['marked']))}" if y["marked"] else "") + ". The market rose on "
             f"{N['markets']['spx']['up_share']['all']:.0f}% of S&amp;P sessions and {N['markets']['sensex']['up_share']['all']:.0f}% of Sensex sessions in November, "
             "which sets each market's chance figure.</p>")
    o.append(yc_all_html(y.get("all_methods")))
    # long records
    o.append("<h3>The long records</h3><div class='wrap'><table><thead><tr><th>Test (yoga at sunrise unless stated)</th><th class='n'>Every call: right</th><th class='n'>Chance</th>"
             "<th class='n'>p</th><th class='n'>Moves of 0.5%+: right</th><th class='n'>Chance</th><th class='n'>p</th></tr></thead><tbody>")
    rows = [("S&amp;P, " + E(L["spx"]["window"]), L["spx"]["main"]), ("Sensex, " + E(L["sensex"]["window"]), L["sensex"]["main"]),
            ("S&amp;P, " + E(L["spx_1928"]["window"]), L["spx_1928"]["main"])]
    for mk in ("spx", "sensex"):
        rows += [(f"{E(SHORT[mk])}, {E(k)}", v) for k, v in L[mk]["halves"].items()]
        rows += [(f"{E(SHORT[mk])}, {E(k)}", v) for k, v in L[mk]["readings"].items()]
        if "session_only" in L[mk]:
            rows.append((f"{E(SHORT[mk])}, the session only (open to close)", L[mk]["session_only"]))
        rows += [(f"{E(SHORT[mk])}, bullish yogas only", L[mk]["bullish_list"]), (f"{E(SHORT[mk])}, bearish yogas only", L[mk]["bearish_list"])]
    for lab, s in rows:
        o.append(f"<tr><td>{lab}</td>{sc(s['all'])}{sc(s['rule'])}</tr>")
    o.append("</tbody></table></div><div class='wrap'><table><thead><tr><th>Yoga (2000–2026)</th><th>Call</th><th class='n'>S&amp;P: right, moves of 0.5%+</th><th class='n'>Chance</th>"
             "<th class='n'>q</th><th class='n'>Sensex: right</th><th class='n'>Chance</th><th class='n'>q</th></tr></thead><tbody>")
    for ys, yx in zip(L["spx"]["yogas"], L["sensex"]["yogas"]):
        o.append(f"<tr><td>{E(ys['yoga'])}</td><td>{chip(ys['call'], tone(ys['call']))}</td>{sc(ys['rule'], False)}<td class='n'>{ys['q']}</td>"
                 f"{sc(yx['rule'], False)}<td class='n'>{yx['q']}</td></tr>")
    o.append("</tbody></table></div><p class='s'>q: Benjamini–Hochberg over the 16 yoga–market tests. No yoga comes close to passing.</p>")
    # where 65-74% comes from
    s, x = L["spx"], L["sensex"]
    o.append("<h3>Where “65 to 74%” comes from</h3><div class='wrap'><table><thead><tr><th>Check</th><th>S&amp;P</th><th>Sensex</th></tr></thead><tbody>")

    def pc(r):
        return f"{r['all']['hit']}% vs {r['all']['chance']}% (p {r['all']['p']}); 0.5%+ moves {r['rule']['hit']}% vs {r['rule']['chance']}%"
    o.append(f"<tr><td>Last 12 months ({E(x['recent']['window'])})</td><td class='s'>{pc(s['recent']['last12'])}</td><td class='s'><b>{pc(x['recent']['last12'])}</b></td></tr>")
    o.append(f"<tr><td>Same 12 months, yoga at the open</td><td class='s'>{pc(s['recent']['readings']['yoga at the open'])}</td><td class='s'>{pc(x['recent']['readings']['yoga at the open'])}</td></tr>")
    o.append(f"<tr><td>The 25 years before</td><td class='s'>{pc(s['recent']['before'])}</td><td class='s'>{pc(x['recent']['before'])}</td></tr>")
    o.append(f"<tr><td>Random lists of 3 bullish + 5 bearish yogas scoring as high in those 12 months</td><td class='n'>{s['recent']['as_good_pct']}%</td><td class='n'>{x['recent']['as_good_pct']}%</td></tr>")
    o.append(f"<tr><td>Best possible list on those 12 months, picked afterwards</td><td class='s'>{s['recent']['best']['hit']}% ({E(', '.join(s['recent']['best']['bullish']))} / "
             f"{E(', '.join(s['recent']['best']['bearish']))})</td><td class='s'>{x['recent']['best']['hit']}% ({E(', '.join(x['recent']['best']['bullish']))} / {E(', '.join(x['recent']['best']['bearish']))})</td></tr>")

    def roll(r):
        return (f"best {r['best']}% (to {r['best_end']}), worst {r['worst']}%; {r['at65']} of {r['windows']} stretches at 65%+; chance alone gives a best stretch this high in "
                f"{r['chance_reach_pct']}% of 2,000 runs")
    o.append(f"<tr><td>Rolling 12-month stretches, 2000–2026</td><td class='s'>{roll(s['rolling12'])}</td><td class='s'>{roll(x['rolling12'])}</td></tr>")
    o.append(f"<tr><td>Months at 65%+ (median {s['months']['median_calls']:.0f} calls a month)</td><td class='s'>{s['months']['at65_pct']}% of {s['months']['months']} (chance "
             f"{s['months']['chance_pct']}%)</td><td class='s'>{x['months']['at65_pct']}% of {x['months']['months']} (chance {x['months']['chance_pct']}%)</td></tr>")

    def fit(f):
        return (f"fitted year {f['fitted_range'][0]}–{f['fitted_range'][1]}% (median {f['fitted_median']}%); next year {f['next_pooled']}% pooled "
                f"(range {f['next_range'][0]}–{f['next_range'][1]}%, {f['next_at65']} of {len(f['fits'])} at 65%+)")
    o.append(f"<tr><td>Best list fitted on one year, traded the next (25 times)</td><td class='s'>{fit(s['fit_next'])}</td><td class='s'>{fit(x['fit_next'])}</td></tr>")

    def wf(w):
        return f"{w['fitted']['hit']}% on 2000–2013 → {w['after']['hit']}% vs {w['after']['chance']}% on 2013–2026 (p {w['after']['p']})"
    o.append(f"<tr><td>Best list picked on 2000–2013, scored on 2013–2026 (0.5%+ moves)</td><td class='s'>{wf(s['walk_forward'])}</td><td class='s'>{wf(x['walk_forward'])}</td></tr>")
    o.append(f"<tr><td>The claimed list among {s['random_lists']['draws']:,} random lists, 2000–2026</td><td class='s'>{s['random_lists']['as_good_pct']}% do as well</td>"
             f"<td class='s'>{x['random_lists']['as_good_pct']}% do as well</td></tr>")
    o.append("</tbody></table></div>")
    # forward calls
    fw = [r for r in F["calls"] if dt.date.fromisoformat(r["date"]) <= b and any((r.get(mk) or {}).get("call") in ("Bullish", "Bearish") or (r.get(mk) or {}).get("closed")
                                                                             for mk in ("spx", "sensex"))]
    o.append(f"<h3>Calls from {dt.date.fromisoformat(F['start']):%d %b} (after the post), to {b:%d %b}</h3><div class='wrap'><table><thead><tr><th>Date</th>"
             "<th>S&amp;P: yoga at New York sunrise</th><th>Call</th><th class='n'>Move</th><th>Result</th><th>Sensex: yoga at Mumbai sunrise</th><th>Call</th>"
             "<th class='n'>Move</th><th>Result</th></tr></thead><tbody>")
    for r in fw:
        d = dt.date.fromisoformat(r["date"])
        o.append(f"<tr><td class='n'>{d:%a %d %b}</td>{call_cells(r.get('spx'))}{call_cells(r.get('sensex'))}</tr>")
    fs = F["score"]
    o.append("</tbody></table></div><p class='s'>Only days with a call (or a holiday) in either market are listed; other yogas make no call. Scored so far: "
             + "; ".join(f"{E(SHORT[mk])} {fs[mk]['all']['right']} of {fs[mk]['all']['n']}" for mk in ("spx", "sensex"))
             + ". Each day's card shows that day's calls. Full detail in yoga_claim_ET.json.</p>")
    return "".join(o)



# ------------------------------------------------------------------ tithi (tools/tithi_study.py; user, 2 Dec 2026)
TITHI_SPECIAL = ("Ekadashi", "Purnima", "Amavasya")


def ti_rec(T, mk, n, short=False):
    """The record of tithi n (1..30) at sunrise on market mk."""
    r = T["markets"][mk]["tithis"][n - 1]["all"]
    if short:
        return f"{SHORT[mk]} {r['up']}% vs {r['chance']}%"
    return f"{SHORT[mk]} up {r['up']}% vs {r['chance']}% (p {r['p']})"


def ti_line(T, d):
    """The day card's tithi line: the tithi at each market's sunrise and its record."""
    s = T["sunrise_tithi"].get(str(d))
    if not s:
        return ""
    bits = []
    for mk, city in (("spx", "New York"), ("sensex", "Mumbai")):
        if mk in s:
            bits.append(f"at {city} sunrise {E(tithi_txt(s[mk]))} <span class='s'>({E(ti_rec(T, mk, s[mk]))} since 2000)</span>")
    return "<b>Tithi</b>: " + "; ".join(bits) + " <span class='s'>(<a href='#tithi'>details</a>; at chance)</span>"


def ti_span_text(x):
    s_ = dt.datetime.fromisoformat(x["start"])
    e_ = dt.datetime.fromisoformat(x["end"]) if x["end"] else None
    return (("before " if x["started_before"] else "") + f"{s_:%a %d %b %H:%M}" + (f" – {e_:%a %d %b %H:%M}" if e_ else " –"))


def ti_cell(r):
    if not r.get("n"):
        return "–"
    return f"{r['up']}% vs {r['chance']}% <span class='s'>(p {r['p']})</span>"


def tithi_html(T, a, b, closed=None):
    closed = closed or {}
    m = T["markets"]
    o = ["<h2 id='tithi'>Panchang: tithi and Bhadra</h2><h3>Tithi: every tithi tested</h3>",
         f"<p class='s'>The tithi in force at local sunrise (New York for the S&amp;P, Mumbai for the Sensex), as a panchang reads it; {E(T['window'][0])} – {E(T['window'][1])}. "
         "A session counts as up when it closed above the previous close; chance is the share of sessions that rose in the same years, so a tithi is not credited with the "
         "market's trend. The catalogue's tithi rules (Ekadashi on Friday, Kshay and Vriddhi tithi, Shukla Trayodashi on Tuesday or Saturday) keep their own records in the "
         "day cards. Built by tools/tithi_study.py.</p>",
         "<div class='callout'><b>Reading:</b><ul>" + "".join(f"<li>{E(v)}</li>" for v in T["verdict"]) + "<li><b>No tithi holds after correction</b>, so tithi is shown for "
         "information with its record and is not added to the signals.</li></ul></div>",
         "<div class='wrap'><table><thead><tr><th>Tithi</th><th>Group</th><th class='n'>S&amp;P: up vs chance</th><th class='n'>2000–13 / 2013–26</th>"
         "<th class='n'>Sensex: up vs chance</th><th class='n'>2000–13 / 2013–26</th><th class='n'>Size of moves S&amp;P / Sensex</th><th class='n'>BH q (best)</th></tr></thead><tbody>"]
    for i in range(30):
        s, x = m["spx"]["tithis"][i], m["sensex"]["tithis"][i]

        def halves(r):
            return f"{r['first'].get('edge', 0):+.1f} / {r['second'].get('edge', 0):+.1f}"
        q = min(s["all"].get("q", 1), x["all"].get("q", 1))
        o.append(f"<tr><td><b>{E(s['name'])}</b></td><td class='s'>{E(s['group'].split(' (')[0])}</td><td class='n'>{ti_cell(s['all'])}</td><td class='n s'>{halves(s)}</td>"
                 f"<td class='n'>{ti_cell(x['all'])}</td><td class='n s'>{halves(x)}</td><td class='n'>{s['vol']['size']}× / {x['vol']['size']}×</td><td class='n'>{q:.2f}</td></tr>")
    o.append("</tbody></table></div><p class='s'>Halves are points above (+) or below (−) chance in each half. Size of moves: the day's move against that year's average day (1.00× = normal).</p>")
    o.append("<h3>Groups, special tithis and paksha</h3><div class='wrap'><table><thead><tr><th>Set</th><th class='n'>S&amp;P: up vs chance</th><th class='n'>Sensex: up vs chance</th>"
             "<th class='n'>Size of moves S&amp;P / Sensex</th></tr></thead><tbody>")
    for kind in ("groups", "special"):
        for k in m["spx"][kind]:
            s, x = m["spx"][kind][k], m["sensex"][kind][k]
            o.append(f"<tr><td>{E(k)}</td><td class='n'>{ti_cell(s['all'])}</td><td class='n'>{ti_cell(x['all'])}</td><td class='n'>{s['vol']['size']}× / {x['vol']['size']}×</td></tr>")
    for p in ("Shukla", "Krishna"):
        o.append(f"<tr><td>{p} paksha (all 15 tithis)</td><td class='n'>{ti_cell(m['spx']['paksha'][p]['all'])}</td><td class='n'>{ti_cell(m['sensex']['paksha'][p]['all'])}</td><td class='n'>–</td></tr>")
    c, w = T["consistency"], T["walk_forward"]
    o.append(f"</tbody></table></div><p class='s'>{c['consistent']} tithis leaned the same way on both markets in both halves, against {c['shuffled_mean']} on shuffled outcomes. "
             "Walk-forward (picked on 2000–2013, called on 2013–2026): " + (E(", ".join(f"{k} {v}" for k, v in w["picked"].items())) or "nothing qualified") + "; "
             + "; ".join(f"{SHORT[mk]} {s['hit']}% vs {s['chance']}% of {s['n']}" for mk, s in w["scores"].items() if s.get("n")) + ".</p>")
    o.append(f"<h3>Tithis, {a:%d %b} – {b:%d %b %Y} (ET)</h3><div class='wrap'><table><thead><tr><th>From – to (ET)</th><th>IST</th><th>Tithi</th><th>Rules these sessions (sunrise)</th>"
             "<th>Record</th></tr></thead><tbody>")
    sess = T["sunrise_tithi"]
    for x in T["spans"]:
        s_ = dt.datetime.fromisoformat(x["start"])
        e_ = dt.datetime.fromisoformat(x["end"]) if x["end"] else None
        if (e_ and e_.date() < a) or s_.date() > b:
            continue
        ist = f"{s_.astimezone(IST_TZ):%d %b %H:%M}" + (f" – {e_.astimezone(IST_TZ):%d %b %H:%M}" if e_ else "")
        rule = []
        for d_, v in sess.items():
            dd = dt.date.fromisoformat(d_)
            for mk in ("spx", "sensex"):
                if v.get(mk) == x["tithi"] and s_.date() - dt.timedelta(days=1) <= dd <= (e_.date() if e_ else s_.date()) + dt.timedelta(days=1) and dd <= b:
                    rule.append(f"{SHORT[mk]} {dd:%a %d %b}" + (f" (closed: {closed[(mk, d_)]})" if (mk, d_) in closed else ""))
        o.append(f"<tr><td class='n'>{E(ti_span_text(x))}</td><td class='n s'>{E(ist)}</td><td><b>{E(x['name'])}</b></td><td class='s'>{E(', '.join(rule) or 'no session')}</td>"
                 f"<td class='s'>{E(ti_rec(T, 'spx', x['tithi'], True))}; {E(ti_rec(T, 'sensex', x['tithi'], True))}</td></tr>")
    o.append("</tbody></table></div><p class='s'>A session takes the tithi in force at its city's sunrise, so a tithi that begins after sunrise rules the next day's session. "
             "On a market holiday the day is marked closed.</p>")
    return "".join(o)


# ------------------------------------------------------------------ Bhadra (Vishti karana), December 2026 (user, 2 Dec 2026)
BH_TEST = {"Positive": "Bhadra, positive by the document's rule", "Negative": "Bhadra, negative by the document's rule"}
BH_CLOSE = {"spx": (dt.time(16, 0), ET), "sensex": (dt.time(15, 30), IST_TZ)}
BH_OPEN = {"spx": dt.time(9, 30), "sensex": dt.time(9, 15)}


def bhadra_windows(doc, days):
    """December's Bhadra windows from the 2026-document check (tools/doc_dec2026_check.py), with ET times, the document's
    sec-142 tone parts, the market hours each touches, and the session its record is scored from."""
    open_days = {mk: sorted(dt.date.fromisoformat(x["date"]) for x in days if mk in x["prob"]) for mk in ("spx", "sensex")}
    out = []
    from backtest_market import nyse_early_closes
    early = nyse_early_closes()
    for r in doc["bhadra_dec"]:
        s_ = dt.datetime.strptime(f"2026 {r['start']}", "%Y %d %b %H:%M").replace(tzinfo=IST_TZ)
        e_ = dt.datetime.strptime(f"2026 {r['end']}", "%Y %d %b %H:%M").replace(tzinfo=IST_TZ)
        if e_ < s_:
            e_ = e_.replace(year=2027)
        r1 = "Positive" if (r["kind"] == "Day") != (r["opens"] == "day") else "Negative"
        r2 = "Negative" if r["loka"] == "Earth" else "Positive"
        touch, scored = [], {}
        for mk in ("spx", "sensex"):
            close_t, tz = BH_CLOSE[mk]
            for d in open_days[mk]:
                a_ = dt.datetime.combine(d, BH_OPEN[mk], tz)
                b_ = dt.datetime.combine(d, early.get(d, close_t) if mk == "spx" else close_t, tz)
                if s_ < b_ and e_ > a_:
                    touch.append(f"{SHORT[mk]} {d:%a %d %b}")
            x = s_.astimezone(tz)
            sd = x.date() + (dt.timedelta(days=1) if x.time() >= (early.get(x.date(), close_t) if mk == "spx" else close_t) else dt.timedelta(0))
            nxt = next((d for d in open_days[mk] if d >= sd), None)
            if nxt:
                scored[mk] = nxt
        out.append(dict(start=s_, end=e_, kind=r["kind"], opens=r["opens"], sign=r["sign"], loka=r["loka"], r1=r1, r2=r2, tone=r["overall"], touch=touch, scored=scored))
    return out


def bh_rec(doc, tone, mk=None, short=False):
    """The 2000-2026 record of Bhadra with this tone (5 sessions from the session it starts in)."""
    if tone not in BH_TEST:
        return "no direction to test" if short else "Neutral: no direction to test (Bhadra overall brings no extra big days)"
    t = doc["tests"][BH_TEST[tone]]
    bits = []
    for m in ((mk,) if mk else ("spx", "sensex")):
        a = t[m]["all"]
        bits.append(f"{SHORT[m]} {a['hit_rate']}% vs {a['base_rate']}%" + ("" if short else f" (p {a['p_value']})"))
    if short:
        return "; ".join(bits)
    return f"{tone} ({'bullish' if tone == 'Positive' else 'bearish'}): " + "; ".join(bits)


def bh_weight(w):
    return "Lean: bearish for the Sensex (the one nominal pass)" if w["tone"] == "Negative" else "Information (at chance)" if w["tone"] == "Positive" else "Information (no direction)"


def bh_line(doc, wins, d):
    """The day card's Bhadra line for every window touching date d (ET)."""
    ws = [w for w in wins if w["start"].astimezone(ET).date() <= d <= w["end"].astimezone(ET).date()]
    if not ws:
        return ""
    bits = []
    for w in ws:
        bits.append(f"{w['start'].astimezone(ET):%a %d %b %H:%M} – {w['end'].astimezone(ET):%a %d %b %H:%M} ET {chip(w['tone'], tone({'Positive': 'Bullish', 'Negative': 'Bearish'}.get(w['tone'], '')))}"
                    f" <span class='s'>touches {E(', '.join(w['touch']) or 'no market hours')}; {E(bh_rec(doc, w['tone']))}</span>")
    return "<b>Bhadra</b>: " + "; ".join(bits) + " <span class='s'>(<a href='#bhadra'>details</a>)</span>"


def bhadra_html(doc, wins):
    v = doc["validation"]
    o = ["<h3 id='bhadra'>Bhadra (Vishti karana), December 2026</h3>",
         "<p class='s'>Bhadra is the Vishti karana: a 6° step of Moon–Sun elongation, eight times a lunar month, each about half a day. Its tone follows the 2026 document's "
         "sec-142 rule, in two parts: (1) a day-type Bhadra opening at night, or a night-type opening by day (Mumbai sunrise and sunset), is positive, otherwise negative; "
         "(2) the Moon's sign gives its loka: Swarg (Aries, Taurus, Gemini, Scorpio) and Patal (Virgo, Libra, Sagittarius, Capricorn) are positive, Earth (the rest) negative. "
         f"When the two agree that is the tone; when they differ it is neutral. Our implementation agrees with the document's 2026 Bhadra table on {v['agree']} of {v['matched']} rows. "
         "The document prints only the Bhadras inside Indian market hours; all eight December windows are listed here.</p>",
         "<div class='callout'><b>How it is used:</b> each Bhadra is shown with its tone and its 2000–2026 record (5 sessions from the session it starts in). "
         "<b>Positive</b> Bhadras are at chance on both markets. <b>Negative</b> Bhadras were bearish on the Sensex (" + E(bh_rec(doc, "Negative", "sensex").split(": ", 1)[1])
         + ", in both halves) but not on the S&amp;P; that is 1 of about 18 tests of the document's December rows, so a pass by chance is expected. "
         "Bhadra therefore stays out of the signal tables: a lean for the Sensex on negative Bhadras, information otherwise.</div>",
         "<div class='wrap'><table><thead><tr><th>Bhadra (ET)</th><th>IST</th><th>Type / opens</th><th>Moon (loka)</th><th>Tone</th><th>Touches market hours</th>"
         "<th>Record from</th><th>Right vs chance, 2000–2026</th></tr></thead><tbody>"]
    for w in wins:
        o.append(f"<tr><td class='n'>{w['start'].astimezone(ET):%a %d %b %H:%M} –<br>{w['end'].astimezone(ET):%a %d %b %H:%M}</td>"
                 f"<td class='n s'>{w['start']:%d %b %H:%M} –<br>{w['end']:%d %b %H:%M}</td>"
                 f"<td class='s'>{w['kind']}, opens by {w['opens']} → {w['r1'].lower()}</td><td class='s'>{E(w['sign'])}, {E(w['loka'])} → {w['r2'].lower()}</td>"
                 f"<td>{chip(w['tone'], tone({'Positive': 'Bullish', 'Negative': 'Bearish'}.get(w['tone'], '')))}</td><td class='s'>{E(', '.join(w['touch']) or 'none')}</td>"
                 f"<td class='s'>{E(', '.join(f'{SHORT[mk]} {d:%a %d %b}' for mk, d in w['scored'].items()))}</td><td class='s'>{E(bh_rec(doc, w['tone'], short=True))}</td></tr>")
    o.append("</tbody></table></div>")
    return "".join(o)


# ------------------------------------------------------------------ 2026 document: every December entry (tools/doc_dec2026_coverage.py; user, 2 Dec 2026)
SIGNS12 = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
COV_LABEL = {"rule": "In the day cards with its record", "sky": "Shown as a planetary change or in the daily sky table",
             "document": "Added from the document (no rule we can test, or blocked)", "not tracked": "Not tracked", "missing": "Missing"}


def navamsa_of(p):
    """D9 sign from a position row (sign + degree text)."""
    m = re.match(r"(\d+)°(\d+)", p["deg"])
    lon = SIGNS12.index(p["sign"]) * 30 + (int(m.group(1)) + int(m.group(2)) / 60 if m else 0)
    return SIGNS12[int(lon // (30 / 9)) % 12]


def cov_row_text(r):
    c = [x for x in r["cells"] if x]
    return " · ".join(c)


def cov_check_text(r):
    k = r.get("check")
    if not k:
        return ""
    if k.get("agree"):
        return f"matches our ephemeris ({k['ours']})"
    if k.get("starts_later_by_hours"):
        return f"our ephemeris starts this {k['starts_later_by_hours']} h later ({k['ours']})"
    return f"differs: ours {k['ours']}; printed {k['printed']}"


def cov_rec(cov):
    cr = cov["chandra_rahu"]["record"]
    return "; ".join(f"{SHORT[mk]} {cr[mk]['all']['hit_rate']}% vs {cr[mk]['all']['base_rate']}% (p {cr[mk]['all']['p_value']})" for mk in ("spx", "sensex"))


def cov_on(cov, d):
    return [r for r in cov["rows"] if r["status"] == "document" and str(d) in r["days"]] if cov else []


def cov_lines(cov, d):
    """Entries that begin or end on d (or last three days or less) in full; the rest are counted as still running."""
    out, running = [], 0
    for r in cov_on(cov, d):
        ds = r["days"]
        if not (str(d) in (ds[0], ds[-1]) and not (str(d) == ds[-1] == "2026-12-31" and len(ds) > 3) or len(ds) <= 3):
            running += 1
            continue
        extra = f" <span class='s'>record 2000–2026 (bullish): {E(cov_rec(cov))}</span>" if r["section"].startswith("Chandra Rahu") else ""
        chk = cov_check_text(r)
        out.append(f"<li><b>{E(r['section'].split(' p.')[0].split(' pp.')[0])}</b>: {E(cov_row_text(r))}{extra}"
                   + (f" <span class='s'>— {E(chk)}</span>" if chk else "") + "</li>")
    if running:
        out.append(f"<li class='s'>{running} more document entries running through today (speed classes and nakshatra vedh): see <a href='#doc26all'>2026 document</a></li>")
    return out


def cov_html(cov):
    t = cov["totals"]
    n = sum(t.values())
    o = ["<h2 id='doc26all'>2026 document: every December entry</h2>",
         f"<p class='s'>Every table of the 2026 document ({E(cov['source'])}), not only the monthly December table: {n} rows fall in December or run into it. "
         "Each was looked for in this calendar on its own dates (one day either side, for IST against ET). Built by tools/doc_dec2026_coverage.py.</p>",
         "<div class='stats' style='margin-bottom:10px'>" + "".join(f"<div class='stat' style='background:var(--card);color:var(--fg);border-color:var(--line)'><b style='color:var(--fg)'>{t.get(k, 0)}</b>{E(COV_LABEL[k])}</div>"
                                                            for k in ("rule", "sky", "document", "not tracked", "missing")) + "</div>",
         "<div class='callout'><b>What was missing, and what is done about it:</b><ul>"
         "<li><b>Nakshatra Vedh of Mars, Mercury, Venus, Jupiter, Saturn, Herschel, Neptune and Pluto</b> and their <b>Speed and Vedh</b> classes were not in the calendar: "
         "the rule layer keeps them out because their speed thresholds cannot be calibrated from the document (Mercury aside), so they cannot be tested. They are now shown on "
         "their days as the document's entries, each checked against our own Sarvatobhadra computation.</li>"
         f"<li><b>Chandra Rahu Vedh (bullish)</b>: now computed (the Moon in one of the three nakshatras Rahu vedhas), shown and backtested: {E(cov_rec(cov))}, at chance.</li>"
         "<li><b>Big Volatile – Major Turning Days</b> (9 and 23 Dec): the document gives the dates but not its method, so they are shown as its dates and cannot be tested.</li>"
         "<li><b>Navamsa (D9) positions</b> of every planet are now in each day's sky table, so the document's D9 tables can be read off it.</li>"
         "<li>“Mercury and Venus both retrograde” (November table, to 11 Dec) is not true in December: the document's own station tables put Mercury direct on 13 Nov and Venus on 14 Nov.</li>"
         "</ul></div>"]
    doc_rows = [r for r in cov["rows"] if r["status"] == "document"]
    o.append("<h3>Added from the document</h3><div class='wrap'><table><thead><tr><th>Table</th><th>Entry</th><th>December dates</th><th>Our check</th></tr></thead><tbody>")
    for r in doc_rows:
        ds = r["days"]
        span = ds[0][5:] + ("" if len(ds) == 1 else " – " + ds[-1][5:]) if len(ds) < 32 else "all month"
        o.append(f"<tr><td class='s'>{E(r['section'])}</td><td>{E(cov_row_text(r))}</td><td class='n'>{E(span)}</td><td class='s'>{E(cov_check_text(r) or r['found'])}</td></tr>")
    o.append("</tbody></table></div>")
    o.append(f"<h3>Chandra Rahu Vedh in December (ET)</h3><div class='wrap'><table><thead><tr><th>Moon in</th><th>Rahu in</th><th>Side</th><th>ET</th><th>IST</th></tr></thead><tbody>")
    for w in cov["chandra_rahu"]["december"]:
        s_, e_ = dt.datetime.fromisoformat(w["start_et"]), dt.datetime.fromisoformat(w["end_et"])
        if e_.date() < dt.date(2026, 12, 1):
            continue
        o.append(f"<tr><td>{E(w['moon'])}</td><td>{E(w['rahu'])}</td><td>{E(w['side'])}</td><td class='n'>{s_:%a %d %b %H:%M} – {e_:%a %d %b %H:%M}</td>"
                 f"<td class='n s'>{E(w['start_ist'])} – {E(w['end_ist'])}</td></tr>")
    o.append("</tbody></table></div>")
    o.append("<details class='sub'><summary>All rows with where each one is shown</summary><div class='wrap'><table><thead><tr><th>Table</th><th>Entry</th><th>Status</th><th>Shown as</th></tr></thead><tbody>")
    order = {"document": 0, "rule": 1, "sky": 2, "not tracked": 3, "missing": -1}
    for r in sorted(cov["rows"], key=lambda r: (order.get(r["status"], 9), r["section"])):
        o.append(f"<tr><td class='s'>{E(r['section'])}</td><td class='s'>{E(cov_row_text(r))}</td><td class='s'>{E(COV_LABEL.get(r['status'], r['status']))}</td>"
                 f"<td class='s'>{E(r.get('found') or '')}</td></tr>")
    o.append("</tbody></table></div></details>")
    return "".join(o)


# ------------------------------------------------------------------ the December events table regenerated by us (tools/doc_dec2026_compare.py; user, 3 Dec 2026)
def _ist_ts(s):
    return dt.datetime.fromisoformat(s) if s else None


def _hm(t, ref=None):
    if not t:
        return ""
    return f"{t:%H:%M}" if ref and t.date() == ref else f"{t:%d-%b %H:%M}"


def cmp_html(cmp):
    s = cmp["summary"]
    o = ["<h3 id='doccmp'>The December events table, row by row: the document's and ours</h3>",
         f"<p class='s'>Every one of the document's {s['printed']} rows (pp.292–293, IST) next to the same event regenerated by us from the ephemeris with the document's own "
         "conventions (Mumbai sunrise for tithis, Indian market hours for the D9 and Thursday rows). Built by tools/doc_dec2026_compare.py.</p>",
         "<div class='stats' style='margin-bottom:10px'>" + "".join(
             f"<div class='stat' style='background:var(--card);color:var(--fg);border-color:var(--line)'><b style='color:var(--fg)'>{v}</b>{E(k)}</div>"
             for k, v in (("rows printed", s["printed"]), ("same (within 2 min) or same date", s["same"]), ("time differs", s["differs"]), ("missing in ours", s["missing"]),
                          ("in ours, not printed", s["ours_only"]))) + "</div>",
         "<div class='wrap'><table><thead><tr><th style='min-width:210px'>Astro event</th><th>Document (IST)</th><th>Ours (IST, then ET)</th><th class='n'>Diff</th>"
         "<th>Inference (document)</th><th>Match</th></tr></thead><tbody>"]
    for r in cmp["rows"]:
        p, ours = r["printed"], r["ours"] or {}
        pd_ = f"{p['start'][8:]}-{dt.date.fromisoformat(p['start']):%b}" if p["start"] else ""
        pe_ = (f"{p['end'][8:]}-{dt.date.fromisoformat(p['end']):%b}" if p["end"] and p["end"][:2] == "20" else (p["end"] or ""))
        doc_t = f"{pd_} {p['start_time']}".strip() + (f" → {pe_} {p['end_time']}".rstrip() if (pe_ or p["end_time"]) else "")
        os_, oe = _ist_ts(ours.get("start")), _ist_ts(ours.get("end"))
        our_t = (f"{os_:%d-%b %H:%M}" if os_ else "") + (f" → {_hm(oe, os_.date() if os_ else None)}" if oe else "")
        our_et = (f"{os_.astimezone(ET):%a %d %b %H:%M}" if os_ else "") + (f" → {_hm(oe.astimezone(ET), os_.astimezone(ET).date() if os_ else None)}" if oe else "")
        diff = ", ".join(f"{x:+d} min" for x in r.get("diffs") or []) or "–"
        st = r["status"]
        cls = "ok" if st.startswith("same") else "bad" if st.startswith("missing") else "t-vo"
        short = ("same date" if st.startswith("same date") else "same" if st.startswith("same") else "differs: document misprint" if "misprint" in st or "repeats" in st
                 else st)
        o.append(f"<tr><td style='min-width:210px'><b>{E(p['event'])}</b><div class='s'>{E(ours.get('basis', ''))}</div></td><td class='n'>{E(doc_t)}</td>"
                 f"<td class='n'>{E(our_t or ours.get('event', '–'))}<div class='s'>{E(our_et) or ''}</div></td><td class='n'>{diff}</td>"
                 f"<td>{chip(p['inference'][:40], tone(p['tone'] or p['inference']))}</td><td class='{cls}' title='{E(st)}'>{E(short)}</td></tr>")
    o.append("</tbody></table></div>")
    o.append("<h4>In ours, not in the document's table</h4><div class='wrap'><table><thead><tr><th>Event</th><th>Ours (IST)</th><th>Ours (ET)</th><th>Tone</th><th>Why the document does not print it</th></tr></thead><tbody>")
    for x in cmp["ours_only"]:
        a_, b_ = _ist_ts(x["start"]), _ist_ts(x["end"])
        o.append(f"<tr><td>{E(x['event'])}<div class='s'>{E(x['basis'])}</div></td><td class='n'>{a_:%d-%b %H:%M} → {_hm(b_, a_.date())}</td>"
                 f"<td class='n s'>{a_.astimezone(ET):%a %d %b %H:%M} → {_hm(b_.astimezone(ET), a_.astimezone(ET).date())}</td>"
                 f"<td>{chip(x['inference'][:30], tone(x['inference']))}</td><td class='s'>{E(x['reason'])}</td></tr>")
    o.append("</tbody></table></div><p class='s'>The two time differences are the document's own misprint: both Saturn vedha rows print 11 Dec 20:54, which repeats the 9 Oct "
             "time; its Saturn table gives the station, where the vedha switches from Right to Front, at 05:02 (ours 05:01).</p>")
    return "".join(o)


def cmp_on(cmp, d):
    """Our rows the document does not print, touching date d (ET)."""
    if not cmp:
        return []
    out = []
    for x in cmp["ours_only"]:
        a_, b_ = _ist_ts(x["start"]).astimezone(ET), _ist_ts(x["end"]).astimezone(ET)
        if a_.date() <= d <= b_.date():
            out.append((x, a_, b_))
    return out


# ------------------------------------------------------------------ December so far, and the Sensex 2-3 Dec post-mortem (tools/december_postmortem.py; user, 4 Dec 2026)
def dec_html(pm, sr=None):
    if not pm:
        return ""
    lab, _ = oos_numbers(sr) if sr else (None, None)
    rs = pm["rule"]["markets"]["sensex"]
    sp = pm["rule"]["markets"]["spx"]
    cur, cx, vo = pm["current_episode"], pm["context"], pm["volatility"]
    o = ["<h2 id='decsofar'>December so far: what the calendar said and what happened</h2>",
         "<div class='wrap'><table><thead><tr><th>Session</th><th>Market</th><th>Label</th><th class='n'>Model: rise that day</th><th class='n'>Move</th><th class='n'>Day range</th><th>Result</th></tr></thead><tbody>"]
    for t in sorted(pm["table"], key=lambda t: (t["date"], t["market"])):
        cls = "ok" if (t["result"] or "").startswith("right") else "bad" if (t["result"] or "").startswith("wrong") else "s"
        o.append(f"<tr><td class='n'>{dt.date.fromisoformat(t['date']):%a %d %b}</td><td>{SHORT[t['market']]}</td><td>{chip(t['label'], lab_cls({'sig': t['label'].split()[0], 'st': (t['label'].split() + [''])[1]}, t['market']))}"
                 f"<div class='s'>{E(t['why'])}</div></td><td class='n'>{t['up1']}% <span class='s'>vs {t['base1']}%</span></td><td class='n {'t-up' if t['move'] > 0 else 't-dn'}'>{t['move']:+.2f}%</td>"
                 f"<td class='n'>{t['range']}%</td><td class='{cls}'>{E(t['result'] or 'no label')}</td></tr>")
    o.append("</tbody></table></div>")
    s2 = next(t for t in pm["table"] if t["market"] == "sensex" and t["date"] == "2026-12-02")
    a2 = pm["active_rules"].get("2026-12-02", [])
    bull = [r for r in a2 if r["tone"] == "Bullish" and r["status"] == "Strongest"]
    bear = [r for r in a2 if r["tone"] == "Bearish" and r["status"] == "Strongest"]
    o.append("<h3>Why the Sensex fell on 2 and 3 Dec under a “Bullish Moderate” label</h3><div class='callout'><ul>"
             f"<li><b>The label rested on one rule:</b> {E(pm['rule']['title'])} ({E(pm['rule']['source'])}), the Moon in the 6th or 8th sign from Rahu, Bullish. "
             f"It qualified because it beat chance in both halves on both indices, but its edge is small. Scored as it was built (5 sessions from the close before the episode), "
             f"the Sensex rose {rs['episodes']['all']['hit']}% of the time against {rs['episodes']['all']['chance']}% by chance; "
             f"2000–13 {rs['episodes']['first']['hit']}% vs {rs['episodes']['first']['chance']}%, 2013–26 {rs['episodes']['second']['hit']}% vs {rs['episodes']['second']['chance']}%.</li>"
             f"<li><b>Read day by day, as the calendar paints it, the edge is about 2 points:</b> Sensex up on {rs['days']['all']['up']}% of those sessions against {rs['days']['all']['chance']}% "
             f"(p {rs['days']['all']['p']}); last three years {rs['days']['recent']['up']}% vs {rs['days']['recent']['chance']}%. The model said the same: a "
             f"{s2['up1']}% chance of a rise against {s2['base1']}% normally, so a fall had a {100 - s2['up1']:.1f}% chance each day. “Moderate” describes the rule's p-value, not the size of the edge.</li>"
             f"<li><b>Sensex-only evidence was split:</b> on 2 Dec the Sensex's strongest bullish rules ({E(', '.join(r['title'] for r in bull))}) were matched by its strongest bearish ones "
             f"({E(', '.join(r['title'] + ' ' + r['record'] for r in bear))}). The bearish ones did not enter the label because they did not also hold on the S&amp;P.</li>"
             f"<li><b>The label is a 5-session lean, not two day calls:</b> the episode is scored from the {E(cur.get('entry_date', ''))} close ({cur.get('entry_close')}) over 5 sessions; "
             f"after {cur.get('sessions_so_far')} sessions it is {cur.get('so_far_pct'):+.2f}%, and it needs a close above {cur.get('needed_close')} by the 5th session to count as right. "
             f"Of past episodes that opened with two down sessions ({rs['open_two_down']['share_of_episodes']}% of them), {rs['open_two_down']['finished_up']} finished up and "
             f"{rs['open_two_down']['finished_down']} down.</li>"
             f"<li><b>The same label on the S&amp;P</b> was right and wrong by a few hundredths of a percent (−0.04%, +0.06%); its day-by-day record is "
             f"{sp['days']['all']['up']}% vs {sp['days']['all']['chance']}%.</li>"
             f"<li><b>Volatility, not direction, was the louder signal:</b> Solar return's daily call for 30 Nov – 4 Dec was Volatile (Mars square Uranus) and its month reading “further weakness”; "
             f"Global Predictions warned of “renewed instability”. The day ranges were {vo['dec2_range']}% and {next((t['range'] for t in pm['table'] if t['market'] == 'sensex' and t['date'] == '2026-12-03'), '')}% "
             f"against a {vo['median_range_last_year']}% median over the past year: wider than usual, not extreme.</li>"
             f"<li><b>Price context:</b> 30 Nov was a {cx['nov30_move']:+.2f}% day to {cx['nov30_close']} (below the year's high of {cx['prior_250_high']}). After 2%+ days the Sensex was lower 3 sessions later "
             f"{cx['after_2pct_down3_share']}% of the time against {cx['all_days_down3_share']}% on all days: no warning in that either.</li>"
             "<li><b>Other leans also pointed up and were wrong:</b> " + E("; ".join(f"{d[8:]} Dec: tithi {v['tithi']}; yoga claim {v['yoga']}; 2026 document {', '.join(v['document'])}" for d, v in pm["layers"].items()))
             + ". All of these test at chance.</li>"
             "<li><b>So nothing broke:</b> the calendar showed a small lean that its own out-of-sample review rates at chance (labels on the Sensex were right "
             + (f"{lab['sensex']['hit']}% vs {lab['sensex']['exp']}% " if lab else "at chance ")
             + "in the clean walk-forward), and two down days under a 55% lean is a common outcome. Lessons for the display, not new rules: show a window rule's label once as a "
             "5-session lean with its scoring date, flag days where a market's own strongest rules disagree, and score the episode when it ends.</li></ul></div>")
    return "".join(o)


# ------------------------------------------------------------------ gold karaka rules (user note, 9 Dec 2026; tools/gold_karaka_rules.py)
GK_IDS = {"K-B1": "user_k_b1_karaka_good_sign", "K-B2": "user_k_b2_sun_aspected_by_benefic", "K-B3": "user_k_b3_sun_with_benefic_friendly_sign",
          "K-B4": "user_k_b4_mars_saturn_jupiter_retrograde", "K-B5": "user_k_b5_rahu_or_saturn_watery", "K-B6": "user_k_b6_karaka_trine_or_with_rahu",
          "K-S1": "user_k_s1_karaka_bad_sign", "K-S2": "user_k_s2_karaka_aspected_by_saturn_ketu", "K-S3": "user_k_s3_karaka_with_saturn_ketu",
          "K-S4": "user_k_s4_ketu_watery", "K-S5": "user_k_s5_karaka_trine_or_with_ketu"}


def gk_now(days, today, b):
    """Which karaka rules are active on each day from today to b (from the day cards' gold rules)."""
    out = []
    inv = {v: k for k, v in GK_IDS.items()}
    for x in days:
        d = dt.date.fromisoformat(x["date"])
        if not (today <= d <= b):
            continue
        ks = sorted({inv[r["rule_id"]] for r in x["rules"] if r["rule_id"] in inv})
        out.append((d, ks))
    return out


def gt_html(gt):
    """Gold trading test (gold_trading/run_test.py): our gold calls traded through the Aurum engine. Plain-language section."""
    st = gt["strategies"]
    pr = gt["prices"]
    o = ["<h2 id='goldtrade'>Gold trading test: what if you had traded our calls?</h2>",
         "<p>We gave our daily gold calls to <b>Aurum</b>, a free professional trading-test engine (github.com/zero-was-here/tradingbot, MIT). "
         f"It trades an imaginary <b>$100,000</b> in COMEX gold from {pr['first_session']} to {pr['last_session']}: it <b>buys</b> on bullish days, "
         "<b>sells short</b> on bearish days and <b>stays out</b> on days with no call. It pays realistic trading costs and keeps the risk steady "
         "(position size set so the account would swing about 10% a year; cut back after a 10% fall). "
         "Every call is known before its session, so the engine enters at the session's open.</p>",
         "<p><b>The luck test.</b> We slide each strategy's calls along the calendar 300 times (same number of buys, sells and days out, same trading costs) "
         "and trade those look-alikes too. A real edge should beat at least 95 of every 100 look-alikes.</p>",
         "<div class='wrap'><table><thead><tr><th>Strategy</th><th>$100,000 became</th><th>Per year</th><th>Worst fall</th>"
         "<th>Days in the market</th><th>Better than … of look-alikes</th><th>2013–19 / 2020–26</th><th>Verdict</th></tr></thead><tbody>"]
    for k in ("label_mh", "karaka", "label", "v1", "hold", "trend"):
        r = st.get(k)
        if not r:
            continue
        c = r.get("calls")
        inm = f"{(c['long'] + c['short']) / (c['long'] + c['short'] + c['flat']) * 100:.0f}%" if c else "100%" if k == "hold" else "–"
        ch = f"{r['chance']['share_beaten']:.0f}%" if r.get("chance") else "–"
        hp = r["sharpe_by_period"]
        per = " / ".join("–" if v is None else ("good" if v > 0.2 else "flat" if v > -0.2 else "bad") for v in hp.values())
        v = r.get("verdict") or ("for comparison" if k == "hold" else "for comparison (no astrology)")
        cls = "ok" if v.startswith("promising") else "bad" if v.startswith("no better") else "s"
        o.append(f"<tr><td><b>{E(r['name'])}</b></td><td class='n'>${r['final']:,}</td><td class='n'>{r['per_year_pct']:+.1f}%</td>"
                 f"<td class='n'>{r['worst_drop_pct']:.0f}%</td><td class='n'>{inm}</td><td class='n'>{ch}</td><td class='s'>{per}</td><td class='{cls}'>{E(v)}</td></tr>")
    o.append("</tbody></table></div>")
    mh, kk, hold = st["label_mh"], st["karaka"], st["hold"]
    o.append("<div class='callout'><b>What it means, in plain words</b><ul>"
             f"<li><b>One thing passed: the gold calls marked Moderate or High.</b> Trading only those turned $100,000 into ${mh['final']:,}, "
             f"with a worst fall of just {abs(mh['worst_drop_pct']):.0f}%, while being in the market on only about one day in five. "
             f"It beat {mh['chance']['share_beaten']:.0f}% of the look-alikes and made money in both halves ("
             + ("stronger before 2020" if mh["sharpe_by_period"]["2013-2019"] > 1.25 * mh["sharpe_by_period"]["2020-2026"]
                else "stronger from 2020" if mh["sharpe_by_period"]["2020-2026"] > 1.25 * mh["sharpe_by_period"]["2013-2019"] else "about equally")
             + ").</li>"
             f"<li><b>It is promising, not proven.</b> We tested four astrology strategies here, and many more ideas over the project, so one good result can still be luck. "
             "Paper-trade it (write down each trade, no money) through 2027 before using real money.</li>"
             f"<li><b>Your karaka rules looked good overall (${kk['final']:,}) but are not stable:</b> all the gain came in 2013–2019; from 2020 they lost.</li>"
             "<li><b>The everyday gold label (mostly Low) and model v1 were no better than luck.</b> Low labels stay as leans, as the calendar already shows them.</li>"
             f"<li><b>Simply holding gold made the most (${hold['final']:,})</b>, but it was in the market every day and fell {abs(hold['worst_drop_pct']):.0f}% at worst. "
             "The price-trend rule with no astrology lost a little, so this period was not easy for rule-based trading.</li></ul></div>")
    return "".join(o)


def gt_next_html(gt, gsig):
    """How to use the gold trading test now: the next Moderate / High gold calls and the position size."""
    sz = gt["sizing_now"]
    nxt = [r for r in (gsig or []) if r["st"] in ("Moderate", "High") and r["to"] >= gt["prices"]["last_session"]]
    o = ["<h3>How to use it</h3><ul>",
         "<li><b>Trade only gold calls marked Moderate or High.</b> Ignore Low labels for trading. Today's gold label is Low, so the test says: no trade now.</li>",
         f"<li><b>Size:</b> gold moves about {sz['gold_vol_pct']:.0f}% a year at present, so a full position for every $100,000 is about "
         f"<b>{sz['oz_full_call']:.0f} oz</b> (about one-tenth of a 100-oz contract, or {max(1, round(sz['oz_full_call'] / 10))} micro contract{'s' if round(sz['oz_full_call'] / 10) > 1 else ''} of 10 oz). "
         "Halve it after a 10% fall in the account.</li>",
         "<li><b>Next Moderate or High gold calls:</b>"]
    if nxt:
        o.append("<div class='wrap'><table><thead><tr><th>From</th><th>To</th><th>Call</th><th>Why</th></tr></thead><tbody>")
        for r in nxt:
            f0, t0 = dt.date.fromisoformat(r["frm"]), dt.date.fromisoformat(r["to"])
            o.append(f"<tr><td class='n'>{f0:%a %d %b %Y}</td><td class='n'>{t0:%a %d %b %Y}</td><td>{chip(r['sig'] + ' ' + r['st'], 'up' if r['sig'] == 'Bullish' else 'dn')}</td>"
                     f"<td class='s'>{E('; '.join(r['why']))}</td></tr>")
        o.append("</tbody></table></div>")
    else:
        o.append(" none listed yet.")
    o.append("</li></ul><p class='s'>The test used the walk-forward version of the labels (the data-picked parts re-chosen on 2000–2013 only); the calendar shows the full version, "
             "which can differ on some days. Prices: COMEX gold futures, daily. Costs: spread 0.30 $/oz, slippage 0.02 $/oz plus 2% of the day's range per trade. "
             f"Engine: Aurum commit {gt['engine']['commit'][:7]}, run from <code>gold_trading/</code>; results in <code>build/pdfref/gold_trading_test_ET.json</code>.</p>")
    return "".join(o)


def gk_html(gk, days, today, b, recs=None):
    if not gk:
        return ""
    r = gk["rules"]
    if recs is None:                       # the gold report's 26-year records (tools/backtest_gold.py --years 26), as the day cards carry them
        gb = OUT / "gold_backtest_2000-11-20_to_2026-11-20_ET.json"
        recs = {}
        if gb.exists():
            for x in json.load(open(gb))["rules"]:
                if x["rule_id"] in GK_IDS.values():
                    dec = x["worked"] + x["failed"]
                    recs[("gold", x["rule_id"])] = dict(text=f"{x['worked']}/{dec} ({x['hit_rate']}% vs {x['base_rate']}%), p {x.get('p_value')}" if dec else "no decided cases")
    o = ["<h2 id='goldk'>Gold: the karaka rules (your note, 9 Dec 2026)</h2>",
         "<p class='s'>Karakas of gold: Sun, Jupiter, Mars. Six bullish and five bearish transit rules, added to the catalogue as K-B1 … K-S5 (finastro/pdfref/user_rules.py), "
         "so they appear in every day card's gold rules with their records. None of them was in the project before in this form; nearest were Mars retrograde (TA S34 A1), "
         "Rahu and Mars together (TA S34 A4), Rahu in Cancer (TA S34 A12) and your earlier Sun notes U2 / U4. Friendly and inimical signs follow the natural friendships (BPHS Ch.3); "
         "K-S2 uses whole-sign drishti (Saturn 3/7/10, Ketu 7), while K-S3 uses conjunctions; trine = the 5th or 9th sign. Tested on COMEX gold, "
         f"{E(gk['window'][0])} – {E(gk['window'][1])} ({gk['sessions']} sessions). Built by tools/gold_karaka_rules.py.</p>",
         "<div class='wrap'><table><thead><tr><th>Rule</th><th class='n'>Sessions on</th><th class='n'>Session up / down as stated vs chance</th><th class='n'>2000–13 / 2013–26</th>"
         "<th class='n'>Episodes (§6) right vs chance</th><th class='n'>Gold report record (26 years)</th><th class='n'>BH q</th></tr></thead><tbody>"]
    for k, v in r.items():
        a, f, s_, e = v["daily"]["all"], v["daily"]["first"], v["daily"]["second"], v["episodes"]["all"]
        rec = (recs or {}).get(("gold", GK_IDS[k]), {}).get("text", "–")
        # Older archived study files label K-S2 as Saturn-only.
        title = "Sun, Mars or Jupiter aspected by Saturn (3/7/10) or Ketu (7)" if k == "K-S2" else v["title"]
        o.append(f"<tr><td><b>{k}</b> {chip(v['tone'], tone(v['tone']))}<div class='s'>{E(title)}</div></td><td class='n'>{v['share_of_sessions']}%</td>"
                 f"<td class='n'>{a['hit']}% vs {a['chance']}% <span class='s'>(p {a['p']})</span></td><td class='n s'>{f['hit']} / {f['chance']} · {s_['hit']} / {s_['chance']}</td>"
                 f"<td class='n'>{e['right']}/{e['n']} = {e['hit']}% vs {e['chance']}%</td><td class='n s'>{E(rec)}</td><td class='n'>{a['q']:.2f}</td></tr>")
    dose = gk["retrograde_count"]
    nc = gk["net_call"]
    o.append("</tbody></table></div><div class='callout'><b>Reading:</b><ul>"
             f"<li><b>None of the eleven beats chance</b> (lowest Benjamini–Hochberg q {gk['lowest_q']['q']:.2f}); the episodes (each run scored from the close before it) agree.</li>"
             "<li><b>The dignity rules are almost always on together:</b> with three karakas, one is nearly always in a good sign and another in a bad one "
             f"(K-B1 on {r['K-B1']['share_of_sessions']}% of sessions, K-S1 on {r['K-S1']['share_of_sessions']}%), so as written they cannot separate rising from falling days.</li>"
             "<li><b>More retrograde planets (K-B4) does not help:</b> " + ", ".join(f"{m} retrograde: up {v['up']}% vs {v['chance']}% of {v['n']}" for m, v in dose.items()) + ".</li>"
             f"<li><b>All eleven as one net score</b> (bullish rules on minus bearish rules on, called when not zero): right {nc['all']['hit']}% vs {nc['all']['chance']}% "
             f"(2000–13 {nc['first']['hit']}%, 2013–26 {nc['second']['hit']}%).</li>"
             "<li><b>Conflicts kept, not resolved:</b> this note makes the Sun with Rahu bullish where your earlier note U4 makes it bearish; TA S34 A3 and the 2026 document make the Sun in "
             "Libra (its debilitation) with malefics bullish; TA S34 B6 / B8 make Jupiter in Aries and in Sagittarius bearish. Every rule carries its conflict note.</li>"
             "<li><b>Use:</b> shown on every day card with its record, as information; none enters the gold signals, which are built only from rules that passed their tests.</li></ul></div>")
    rows = gk_now(days, today, b)
    if rows:
        o.append(f"<h3>Active, {today:%d %b} – {b:%d %b}</h3><div class='wrap'><table><thead><tr><th>Dates</th><th>Bullish rules on</th><th>Bearish rules on</th></tr></thead><tbody>")
        cur, start, prev = None, None, None
        spans = []
        for d, ks in rows:
            if ks != cur:
                if cur is not None:
                    spans.append((start, prev, cur))
                cur, start = ks, d
            prev = d
        spans.append((start, prev, cur))
        for a_, b_, ks in spans:
            bu = [k for k in ks if k.startswith("K-B")]
            be = [k for k in ks if k.startswith("K-S")]
            o.append(f"<tr><td class='n'>{a_:%a %d %b}" + ("" if a_ == b_ else f" – {b_:%a %d %b}") + f"</td><td>{E(', '.join(bu) or '–')}</td><td>{E(', '.join(be) or '–')}</td></tr>")
        o.append("</tbody></table></div>")
    return "".join(o)


# ------------------------------------------------------------------ gold in December, day by day (user, 9 Dec 2026)
def golddec_html(sr, days, b):
    pm = sr.get("pm") or {}
    moves = {t["date"]: t for t in pm.get("table", []) if t["market"] == "gold"}
    inv = {v: k for k, v in GK_IDS.items()}
    gj = sr.get("gjc", {}).get("spans", {})
    o = ["<h2 id='golddec'>Gold in December 2026, day by day</h2>"]
    done = [t for t in moves.values() if t["result"]]
    right = sum(1 for t in done if t["result"].startswith("right"))
    big = sum(1 for t in done if t["result"] in ("right", "wrong"))
    rows = [t for t in moves.values()]
    mtd = ""
    if rows:
        first, last = min(rows, key=lambda t: t["date"]), max(rows, key=lambda t: t["date"])
        start_close = first["close"] / (1 + first["move"] / 100)
        mtd = (f"Gold (COMEX GC=F settlement) is {((last['close'] / start_close) - 1) * 100:+.2f}% for December to {dt.date.fromisoformat(last['date']):%d %b} "
               f"({start_close:,.1f} → {last['close']:,.1f}). ")
    o.append(f"<div class='callout'>{mtd}Labelled sessions so far: {len(done)}, right {right} ({big} with a move of 0.5% or more). "
             "The gold label from 2 Dec is Bullish Low on one source rule (U2, Mercury with the Sun), which is at chance out of sample, so read it as a lean. "
             "Each day lists the karaka rules (your 9 Dec note), the other gold rules with a supported record, Model v1.0 and the dated gold notes; every record is 2000–2026.</div>")
    o.append("<div class='wrap'><table><thead><tr><th>Day</th><th>Label</th><th class='n'>Model: up over 5 sessions</th><th>Model v1.0</th><th>Karaka rules on</th>"
             "<th>Other gold rules with a record (bull / bear)</th><th>Notes</th><th class='n'>Move</th></tr></thead><tbody>")
    for x in days:
        d = dt.date.fromisoformat(x["date"])
        if d.month != 12 or d > b:
            continue
        we = d.weekday() >= 5
        closed = "gold" in x["closed"]
        sg = x["signals"]["Gold"][0]
        pr = x["prob"].get("gold") or {}
        ks = sorted({inv[r["rule_id"]] for r in x["rules"] if r["rule_id"] in inv})
        sup = [r for r in x["rules"] if r["rule_id"] not in inv and (r["record"].get("gold") or {}).get("status") in GOOD]
        bull = [r["title"] for r in sup if r["tone"] == "Bullish"]
        bear = [r["title"] for r in sup if r["tone"] == "Bearish"]
        notes = [w["factor"].replace("Event: ", "").replace("Rule: ", "").split(" [")[0] + " (big-move watch)" for w in x["watch"] if w["market"] == "gold" and w["exact"] == x["date"]]
        if x["date"] == "2026-12-11":
            notes.append("Saturn stations direct: gold bottom-watch marker")
        if x["date"] == "2026-12-13":
            notes.append("Jupiter stations retrograde (K-B4 count rises)")
        if x["date"] == "2026-12-16":
            notes.append("Brihat Samhita 42.6 sell window opens (to 14 Jan; eclipse years did worse)")
        for k_, spans in gj.items():
            for a_, b_ in spans:
                if a_ == x["date"]:
                    notes.append(f"gold Jupiter note begins: {k_}")
                if b_ == x["date"] and d < b:
                    notes.append(f"gold Jupiter note ends: {k_}")
        t = moves.get(x["date"])
        mv = f"<span class='{'t-up' if t['move'] > 0 else 't-dn'}'>{t['move']:+.2f}%</span><div class='s'>{E(t['result'] or '')}</div>" if t else ("closed" if closed else ("weekend" if we else ""))
        lab = "–" if we or closed else chip(f"{sg['sig']} {sg['st']}".strip(), lab_cls(sg, "gold"), lab_title(sg, "gold")) + f"<div class='s'>{E(sg['why'])}</div>"
        p5 = f"{pr['all']['up5']:.0f}% <span class='s'>vs {pr['base']['up5']:.0f}%</span>" if pr and not we else "–"
        v1 = x.get("v1") or {}
        bu = ", ".join(k for k in ks if k.startswith("K-B")) or "–"
        be = ", ".join(k for k in ks if k.startswith("K-S")) or "–"
        o.append(f"<tr class='{'s' if we else ''}'><td class='n'><a href='#d{x['date']}'>{d:%a %d}</a></td><td>{lab}</td><td class='n'>{p5}</td>"
                 f"<td class='s'>{E(v1.get('bias', '–'))}</td><td class='s'><span class='t-up'>{E(bu)}</span> / <span class='t-dn'>{E(be)}</span></td>"
                 f"<td class='s'>{len(bull)} / {len(bear)}" + (f"<div>{E('; '.join(bull[:2] + bear[:2])[:140])}</div>" if bull or bear else "") + "</td>"
                 f"<td class='s'>{E('; '.join(notes))}</td><td class='n'>{mv}</td></tr>")
    o.append("</tbody></table></div>" + gold_readings_html(moves) + miss_html(sr.get("mt")) + "<p class='s'>Karaka rules: K-B1 good sign, K-B2 Sun aspected by a benefic, K-B3 Sun with Jupiter or Venus in a friendly sign, K-B4 Mars / Saturn / "
             "Jupiter retrograde, K-B5 Rahu or Saturn watery, K-B6 trine or with Rahu; K-S1 bad sign, K-S2 aspected by Saturn, K-S3 with Saturn or Ketu, K-S4 Ketu watery, K-S5 trine "
             "or with Ketu. All at chance (<a href='#goldk'>details</a>). Moves are the COMEX settlement against the previous one.</p>")
    return "".join(o)


def miss_html(mt):
    """Where the calls went wrong (tools/miss_tracker.py): each wrong gold / silver call, what changed in the sky, and the
    record of every sky state that was on during a miss, including the ones not in our rules."""
    if not mt:
        return ""
    o = ["<h3 id='misses'>Where the calls went wrong (tracker)</h3>",
         "<p>Every wrong gold or silver call is kept here. For each one we list what changed in the sky since the call before, then test every "
         "planetary state that was on during a miss on 26 years of prices (2000–2026, before these days). This covers the signs and nakshatras "
         "of the Sun, Mercury, Venus, Mars, Jupiter, Saturn and Rahu; retrograde, stationary and combust planets; and every pair's sign relation "
         "(together, 2/12, 3/11, 4/10, 5/9, 6/8, 7/7). States not in our rules are tested too. The Moon is left out because it changes daily.</p>",
         "<div class='wrap'><table><thead><tr><th>Day</th><th>Market</th><th>Call</th><th class='n'>Move</th><th>Result</th><th>New in the sky since the call before</th></tr></thead><tbody>"]
    for x in mt["days"]:
        bad = x["result"].startswith("wrong")
        new = E("; ".join(x["new_states"]) or "nothing (only the Moon moved)")
        if x["gone_states"]:
            new += f" <span class='s'>(ended: {E('; '.join(x['gone_states']))})</span>"
        o.append(f"<tr class='{'' if bad else 's'}'><td class='n'>{dt.date.fromisoformat(x['date']):%a %d %b}</td><td>{E(x['market'].title())}</td>"
                 f"<td>{E(x['label'])}" + (f"<div class='s'>published then: {E(x['published'])}</div>" if x.get("published") else "")
                 + f"<div class='s'>{E(x.get('why', ''))}</div></td><td class='n'><span class='{'t-up' if x['move'] > 0 else 't-dn'}'>{x['move']:+.2f}%</span></td>"
                 f"<td class='{'bad' if bad else 'ok'}'>{E(x['result'])}</td><td class='s'>{new}</td></tr>")
    o.append("</tbody></table></div>")
    for m, recs in mt["candidates"].items():
        if not recs:
            continue
        top = recs[:10]
        o.append(f"<p><b>{E(m.title())}: {len(recs)} sky states were on during a miss.</b> The ten with the strongest record:</p>"
                 "<div class='wrap'><table><thead><tr><th>State</th><th>In our rules?</th><th class='n'>Up sessions 2000–2026</th><th class='n'>Normal</th>"
                 "<th class='n'>2000–13 / 2013–26</th><th class='n'>Swings</th><th class='n'>Episodes</th><th class='n'>q</th><th>Verdict</th></tr></thead><tbody>")
        for r in top:
            a = r["all"]
            verdict = "watch: leans against the call in both halves" if r["watch"] else "at chance"
            o.append(f"<tr><td>{E(r['state'])}</td><td class='s'>{E(r['in_rules'] or 'not in our rules')}</td>"
                     f"<td class='n'>{a['up_pct']:.0f}% <span class='s'>({a['up']}/{a['n']})</span></td><td class='n'>{a['base_pct']:.0f}%</td>"
                     f"<td class='n'>{' / '.join(f'{h['up_pct']:.0f}%' if h.get('n') else '–' for h in (r['first'], r['second']))}</td><td class='n'>×{r['vol_ratio']}</td>"
                     f"<td class='n'>{r['episodes']}</td><td class='n'>{r['q']:.2f}</td><td class='{'ok' if r['watch'] else 's'}'>{verdict}</td></tr>")
        o.append("</tbody></table></div>")
    watch = mt["watch"]
    o.append("<div class='callout'><b>What it means, in plain words</b><ul>"
             + ("<li><b>No planetary position explains the misses.</b> None of the states that were on during the wrong days, whether in our rules or not, "
                "has a record that beats chance once the number of states tried is counted (every q is far above 0.10). Their swings are normal too.</li>"
                if not watch else
                f"<li><b>{len(watch)} state(s) to watch:</b> {E('; '.join(w['market'] + ': ' + w['state'] for w in watch))}. They lean against the call in both halves "
                "with q under 0.10. They are not rules: a rule needs a source, then a check on new data.</li>")
             + "<li><b>The real reason is the call itself.</b> Gold's December call came from the same rules all month "
               f"({E('; '.join(sorted({w.strip() for x in mt['days'] if x['market'] == 'gold' for w in x.get('why', '').split(';') if w.strip()})))}), each at chance on its own. "
               "A fixed bullish call is right while gold drifts up and wrong when it falls; it carries no timing.</li>"
             + ("<li><b>The labels were rebuilt on 15 Dec.</b> The full refresh brought your karaka rule K-B1 (added 9 Dec) into the signal table, so 2–15 Dec "
                "now read Bullish Moderate where the calendar showed Bullish Low at the time. The table scores the rebuilt labels; the published ones are shown "
                "under them.</li>" if any(x.get("published") for x in mt["days"]) else "")
             + "<li><b>What did change before the fall:</b> Saturn and Jupiter both went stationary (8–12 Dec) and Saturn turned direct, Jupiter retrograde. "
               "On 26 years of gold, stationary Jupiter sessions rose 49% vs 53% and two slow planets stationary at once rose more often, not less: no edge.</li>"
               "<li>This table updates every time a day is scored, so a state that keeps turning up in misses will show here first.</li></ul></div>")
    o.append(f"<p class='s'>{E(mt['method'])} Made {E(mt['made'])}.</p>")
    return "".join(o)


def gold_readings_html(moves):
    """The day readings for gold given in the chat (build/pdfref/gold_day_readings.json), scored on the settlement move."""
    f = OUT / "gold_day_readings.json"
    if not f.exists():
        return ""
    rd = json.load(open(f))["readings"]
    o = ["<h3 id='goldreadings'>Our day readings for gold, scored</h3><div class='wrap'><table><thead><tr><th>Session</th><th>Written</th><th>Lean</th><th>Reading</th>"
         "<th class='n'>Settlement move</th><th>Result</th></tr></thead><tbody>"]
    for r in rd:
        t = moves.get(r["session"])
        if t:
            mv = t["move"]
            if r["lean"] == "none":
                res = "no lean given"
            elif abs(mv) < 0.5:
                res = f"flat (under 0.5%); direction {'as read' if (mv > 0) == (r['lean'] == 'up') else 'against'}"
            else:
                res = "right" if (mv > 0) == (r["lean"] == "up") else "wrong"
            if r["after_the_fact"] and r["lean"] != "none":
                res = f"not counted (written after the move; {res})"
            mvs = f"<span class='{'t-up' if mv > 0 else 't-dn'}'>{mv:+.2f}%</span>"
        else:
            res, mvs = "pending", "–"
        cls = "ok" if res == "right" else "bad" if res == "wrong" else "s"
        o.append(f"<tr><td class='n'><a href='#d{r['session']}'>{dt.date.fromisoformat(r['session']):%a %d %b}</a></td><td class='s'>{E(r['written'])}"
                 f"{' (after the move)' if r['after_the_fact'] else ''}</td><td>{chip(r['lean'], 'up' if r['lean'] == 'up' else 'dn' if r['lean'] == 'down' else 'nt')}</td>"
                 f"<td class='s'>{E(r['summary'])}<div>Calendar: {E(r['calendar'])}</div></td><td class='n'>{mvs}</td><td class='{cls}'>{E(res)}</td></tr>")
    o.append("</tbody></table></div><p class='s'>Readings are interpretations, not tested rules; a reading written after the move cannot count as a forecast.</p>")
    return "".join(o)


# ------------------------------------------------------------------ all findings in one place (user, 29 Nov 2026)
YF_KEYS = ("market_consistency", "sun_moon", "november_positions", "60day", "fine_positions", "vedic_combos")
WT_PIVOT = "4 stations / ingresses -> swing high or low within +-2 sessions"
WT_ROWS = (("New Moon → up over the next 5 sessions", "1a New Moon -> up over next 5 sessions", "dir"),
           ("Full Moon → down over the next 5 sessions", "1b Full Moon -> down over next 5 sessions", "dir"),
           ("Full Moon ±2 days → more volatile", "1b Full Moon window (+-2 days) volatility", "vol"),
           ("Void-of-course Moon → drifting, smaller moves", "1c Void-of-course Moon (most of the session) volatility", "vol"),
           ("Mercury retrograde → more volatile", "2 Mercury retrograde volatility", "vol"),
           ("±3 days of a Mercury station → more volatile", "2 Mercury station (+-3 days) volatility", "vol"),
           ("Mercury retrograde → sharp reversals (1%+ one day, 1%+ the other way the next)", "2 Mercury retrograde sharp reversals (1%+ either way)", "rev"),
           ("Mars conjunct / square / opposite Saturn or Uranus (2°) → sharp swings", "3 Mars hard aspect to Saturn or Uranus (2 deg) volatility", "vol"),
           ("Mars hard aspect to any planet (2°) → sharp swings", "3 Mars hard aspect to any planet (2 deg) volatility", "vol"))


def oos_numbers(sr):
    """Out-of-sample (clean walk-forward 2013-2026) labels and model, right vs chance, from the November review."""
    nov = sr.get("nov")
    if not nov:
        return None, None
    t = nov["tuning"]
    lab = {mk: (t["labels"][mk].get("walk_forward") or t["labels"][mk])["rows"]["Any strength|d1"] for mk in MKS}
    cl = {"spx": "Model call (2+ points from normal), all layers",
          "gold": "Model call (2+ points from normal), all layers"}
    cl["sensex"], cl["silver"] = cl["spx"], cl["gold"]
    return lab, {mk: t["model"][mk]["rows"][cl[mk]] for mk in MKS}


def _hv(s):
    return f"{s['hit']}% vs {s['chance']}%" if s and s.get("n") else "–"


def wt_cell(R, key, kind):
    if kind == "dir":
        s = R[key]
        return (f"{s['all']['right']}/{s['all']['n']} = {_hv(s['all'])} (p {s['all']['p']})"
                f"<div class='s'>2000–13 {_hv(s['first'])}; 2013–26 {_hv(s['second'])}</div>")
    if kind == "vol":
        s = R[key]
        a, f, g = s["all"], s["first"], s["second"]
        return (f"{a['event']:.2f}× vs {a['other']:.2f}× (p {a['p']:.2f})"
                f"<div class='s'>2000–13 {f['event']:.2f}×; 2013–26 {g['event']:.2f}× · 2%+ days {s['big_day_rate'][0]}% vs {s['big_day_rate'][1]}%</div>")
    if kind == "rev":
        s = R[key]
        return f"{s['event_pct']}% of sessions vs {s['other_pct']}% (p {s['diff']['p']:.2f})"
    if kind == "piv":
        s = R[WT_PIVOT][key]
        return f"{s['with_pivot_pct']}% of {s['events']} vs {s['base_pct']}% (p {s['p']})"
    s = R["5 yoga calls filtered by the rules"][key]
    return f"{_hv(s)} of {s['n']} (p {s['p']})" if s.get("n") else "–"


def wt_record(w, rule):
    """Short record of the rule behind a coming event, both markets."""
    bits = []
    for mk in ("spx", "sensex"):
        R = w["markets"][mk]
        if rule.startswith("1"):
            bits.append(f"{SHORT[mk]} {_hv(R[rule]['all'])}")
        elif rule.startswith("3"):
            bits.append(f"{SHORT[mk]} {R[rule]['all']['event']:.2f}× normal moves")
        else:
            s = R[WT_PIVOT][rule]
            bits.append(f"{SHORT[mk]} pivot {s['with_pivot_pct']}% vs {s['base_pct']}%")
    return "; ".join(bits)


def wt_on(w, d):
    """The traditional-rule events on date d (ET): instants that day, windows covering it."""
    if not w:
        return []
    out = []
    for x in w["sky_now"]:
        s_ = dt.datetime.fromisoformat(x["at"]).date()
        e_ = dt.datetime.fromisoformat(x["end"]).date() if x["end"] else s_
        if s_ <= d <= e_:
            out.append(x)
    return out


def wt_when(x):
    s_ = dt.datetime.fromisoformat(x["at"])
    if not x["end"]:
        return f"{s_:%a %d %b %H:%M}"
    e_ = dt.datetime.fromisoformat(x["end"])
    return ("before " if x.get("already") else "") + f"{s_:%a %d %b} – {e_:%a %d %b}"


def wt_line(w, d):
    ev = wt_on(w, d)
    if not ev:
        return ""
    return ("<b>Traditional timing rules</b> (outside, at chance): " + "; ".join(f"{E(x['text'])} <span class='s'>({E(wt_record(w, x['rule']))})</span>" for x in ev)
            + " <span class='s'>(<a href='#wt'>details</a>)</span>")


def wt_html(w):
    fam = w["family"]
    o = ["<h2 id='wt'>Five traditional timing rules (outside forecast)</h2>",
         "<p class='s'>A rule set you pasted on 29 Nov 2026: lunar-cycle bias (New Moon long bias, Full Moon tops, void-of-course Moon = low conviction), Mercury retrograde caution "
         "near its stations, Mars hard aspects (especially to Saturn or Uranus) for volatility, stations and fast ingresses of Mercury, Venus and Mars as pivot windows within "
         "1–2 days, and never trading astrology alone. They are Western-style (tropical signs, Ptolemaic aspects), so they are scored as an outside forecast and not added to our rules. "
         f"S&amp;P 500 and Sensex, {E(w['window'][0])} – {E(w['window'][1])}, each in its own exchange time. Direction: one call per lunation, the 0.5% rule, chance = the same year's "
         "5-session up (or down) share. Volatility: the day's move against that year's average day (1.00× = normal), standard errors clustered by month. Pivot: the close is the "
         "highest or lowest of the 11 sessions around it, within ±2 sessions of the event.</p>",
         "<div class='wrap'><table><thead><tr><th>Rule as stated</th><th>S&amp;P 500</th><th>Sensex</th></tr></thead><tbody>"]
    rows = list(WT_ROWS) + [(f"{k} → swing high or low within ±2 sessions", k, "piv") for k in w["markets"]["spx"][WT_PIVOT]]
    rows += [(f"Yoga claim's calls, kept only when: {k}", k, "yoga") for k in w["markets"]["spx"]["5 yoga calls filtered by the rules"]]
    for lab, key, kind in rows:
        o.append(f"<tr><td>{E(lab)}</td><td class='n'>{wt_cell(w['markets']['spx'], key, kind)}</td><td class='n'>{wt_cell(w['markets']['sensex'], key, kind)}</td></tr>")
    lo = fam["lowest"][0]
    o.append(f"</tbody></table></div><div class='callout'><b>Reading:</b> across {fam['tests']} tests the lowest Benjamini–Hochberg q is {lo['bh_q']}: none of the five rules "
             "beats chance. The New Moon and Full Moon calls match what the market did in those years anyway. Mars hard aspects to Saturn or Uranus came with "
             "<i>quieter</i> markets, the opposite of the claim. Mars stations were followed by more pivots on the S&amp;P and fewer on the Sensex, so they are not a rule. "
             "Using the rules to filter the yoga claim's calls does not lift them. Rule 5 (never trade astrology alone) is advice and cannot be tested.</div>")
    o.append("<h3>These events, 20 Nov 2026 – 15 Jan 2027 (ET)</h3><div class='wrap'><table><thead><tr><th>When</th><th>Event</th><th>Its rule's record</th></tr></thead><tbody>")
    for x in w["sky_now"]:
        o.append(f"<tr><td class='n'>{E(wt_when(x))}</td><td>{E(x['text'])}</td><td class='s'>{E(wt_record(w, x['rule']))}</td></tr>")
    o.append("</tbody></table></div><p class='s'>Mercury does not station between now and mid-January, so the Mercury-retrograde rule has no date here. "
             "Built by tools/western_timing_rules.py.</p>")
    return "".join(o)


def yf_rows(yf, yoga):
    """The yoga claim's follow-up studies as (question, result, verdict) rows, read from their JSON files."""
    rows = []
    mc = yf.get("market_consistency")
    if mc:
        c, wf = mc["consistency"], mc["walk_forward"]["scores"]
        rows.append(("Does any claimed yoga always fail? (S&amp;P and Sensex, both halves)",
                     f"No claimed yoga fails in all four market-half cells ({len(mc['claimed_failing_everywhere'])} do). Of all 27 yogas, {c['consistent']} lean the same way in all four "
                     f"(chance {c['expected']:.1f}, p {c['p_at_least']:.3f}): up {E(', '.join(c['up']))}; down {E(', '.join(c['down']))}. Picked on 2000–13 and scored on 2013–26: "
                     f"S&amp;P {_hv(wf['spx']['rule'])}, Sensex {_hv(wf['sensex']['rule'])} (p {wf['sensex']['rule']['p']}).", "A small Sensex lean; nothing usable on the S&amp;P"))
    sm = yf.get("sun_moon")
    if sm:
        pdf, bb = sm["paksha_difference"]["bearish"], sm["bearish_beyond_paksha"]
        top = sm["pooled"]["sign"]["rows"][0]
        rows.append(("Sun sign and Moon phase: successes vs failures",
                     f"Best Sun sign {E(top['cell'])} {_hv(top)} (q {top['q']:.2f}); no sign survives the correction. Bearish yogas do better in Shukla paksha "
                     f"({pdf['difference']:+.1f} points, p {pdf['p_two_sided']:.3f}), but markets fall more in Shukla paksha on every day; beyond that, "
                     f"{bb['by_paksha']['Shukla']['excess']:+.1f} vs {bb['by_paksha']['Krishna']['excess']:+.1f} points (p {bb['p_two_sided']:.2f}).", "The paksha effect is the market's, not the yogas'"))
    npz = yf.get("november_positions")
    if npz:
        sp = [p["yoga"] for p in npz["pairs"] if p["split"]]
        rows.append(("November 2026: the same yoga right on one market and wrong on the other",
                     f"{len(sp)} split pairs ({E(', '.join(sp))}). Only the Moon differs between the two sunrises (7–8°); the splits follow the two markets' opposite trends "
                     "(Sensex up, S&amp;P down).", "Explained by the trend, not the sky"))
    r6 = yf.get("60day")
    if r6:
        R = r6["rolling"]["markets"]
        rows.append(("The last 60 days, and every 60-day window since 2001",
                     f"{r6['rolling']['markets']['spx']['windows']} windows. Claimed list: S&amp;P {_hv(R['spx']['scores']['claimed list'])}, Sensex {_hv(R['sensex']['scores']['claimed list'])}. "
                     f"Refitting the list on the previous 60 days: S&amp;P {_hv(R['spx']['scores']['recent-fit list'])}, Sensex {_hv(R['sensex']['scores']['recent-fit list'])}.",
                     "Refitting on recent data does not help"))
    fp = yf.get("fine_positions")
    if fp:
        rows.append(("Small positional differences between a yoga's successes and failures",
                     f"{fp['differences_found']} differences in {fp['discovery_cells']} cells on 2000–13, against {fp['luck']['mean']} on shuffled outcomes ({fp['luck']['share_at_least_real'] * 100:.0f}% "
                     f"of shuffles find as many). On 2013–26, {fp['later']['kept_direction']} of {fp['later']['tested']} kept their direction; as rules {_hv(fp['later']['pooled'])}.",
                     "What chance produces"))
    vc = yf.get("vedic_combos")
    if vc:
        cr, se = vc["classical_rule"]["threshold 1"], vc["search"]
        best = se["cells"][0] if se["cells"] else None
        nxt = ""
        if best and yoga:
            hits = [f"{SHORT[mk]} {dt.date.fromisoformat(r['date']):%a %d %b %Y}" for r in yoga["forward"]["calls"] for mk in ("spx", "sensex")
                    if r.get(mk) and r[mk].get("yoga") == best["yoga"] and r["weekday"] == best["value"]]
            nxt = f" Next: {', '.join(hits[:2])}." if hits else ""
        rows.append(("A classical Moon-strength rule, and a search for 60%+ combinations",
                     f"Rule fixed before testing: {_hv(cr['all'])} of {cr['all']['n']}. Search of {se['cells_tested']} cells: {se['found_2000_2013']} reached 60%+ against "
                     f"{se['shuffled_mean']} by luck." + (f" {E(best['yoga'])} on {E(best['value'])}days: {best['hit']}%, then {_hv(best['later'])} of {best['later']['n']} (p {best['later']['p']})." if best else "")
                     + nxt, "No combination reliably crosses 60%; one to watch"))
    return rows


def yf_html(yf, yoga):
    rows = yf_rows(yf, yoga)
    if not rows:
        return ""
    o = ["<h2 id='yf'>Yoga claim: follow-up studies (29 Nov 2026)</h2>",
         "<p class='s'>Your follow-up questions on the FinAstrology11 yoga claim, each tested on the S&amp;P 500 and Sensex 2000–2026 against chance for the same up/down mix, "
         "with discoveries made on 2000–2013 and scored on 2013–2026. The tools are tools/yoga_*.py; the results are in PROJECT_KNOWLEDGE.md.</p>",
         "<div class='wrap'><table><thead><tr><th>Question</th><th>Result</th><th>Verdict</th></tr></thead><tbody>"]
    for q, r, v in rows:
        o.append(f"<tr><td><b>{q}</b></td><td class='s'>{r}</td><td>{v}</td></tr>")
    o.append("</tbody></table></div>")
    return "".join(o)


def _lab_counts(days, mk, today):
    c = collections.Counter()
    p5, b5 = [], []
    for x in days:
        if dt.date.fromisoformat(x["date"]) < today or mk not in x["prob"]:
            continue
        sg = x["signals"][NAME[mk]][0]
        c[(sg["sig"], sg["st"] or "")] += 1
        p5.append(x["prob"][mk]["all"]["up5"])
        b5.append(x["prob"][mk]["base"]["up5"])
    return c, len(p5), (sum(p5) / len(p5) if p5 else None), (sum(b5) / len(b5) if b5 else None)


def watch_rows(days, sr, today, b):
    """Dated items from every layer between today and b, each with its record and weight."""
    rows = []

    def add(d, what, source, record, weight):
        if today <= d <= b:
            rows.append((d, what, source, record, weight))
    for m in sr["months"]:
        hb = sr["hist"]["by"].get(m["reading"], {})
        add(m["start"].date(), f"NYSE solar month starts {m['start']:%H:%M ET}: {m['asc']} rising, reading “{m['reading']}”", "Solar return",
            f"this reading since 1928: S&P up {hb.get('up')}% of {hb.get('n')} months" if hb else "–", "Lean (the method's daily rule is at chance)")
    for k in sr.get("kartari", []):
        for ka, kb, pair in k["spans"]:
            if ka.date() <= b and kb.date() >= today:
                add(max(ka.date(), today), f"{k['title'].split(' (')[0]} ({pair}), {ka:%d %b} – {kb:%d %b %Y}", "2026 document", "see the January 2027 section", "Lean")
    add(dt.date(2026, 12, 5), "Jupiter with Ketu in Leo ends (Ketu enters Cancer)", "Gold Jupiter note", "“Jupiter afflicted” holds in 69% of months", "Context only")
    add(dt.date(2026, 12, 11), "Saturn stations direct (Pisces 13.7°)", "Gold bottom watch", "Saturn direct within ±30 days at 7 of 24 gold bottoms (29% vs 16% of weeks)", "Watch only")
    add(dt.date(2026, 12, 16), "Brihat Samhita 42.6 gold sell window opens (to 14 Jan 2027; eclipse year)", "New sources", "eclipse years did worse than other years", "Not used")
    for x in days:
        d = dt.date.fromisoformat(x["date"])
        for w in x["watch"]:
            if w["exact"] == x["date"]:
                f = w["factor"].replace("Event: ", "").replace("Rule: ", "").split(" [")[0]
                ok = f in TUNE["vol_ok"].get(w["market"], ()) if TUNE["vol_clean"] else None
                add(d, f"Big-move watch ({SHORT.get(w['market'], w['market'])}): {f} exact", "Volatility factors",
                    "passed the clean test" if ok else "in sample only", "Volatility, no direction" if ok else "Context only")
    for f in sr["gp"]["forecasts"]:
        if f["kind"] != "fade" and dt.date.fromisoformat(f["end"]) >= today:
            add(max(dt.date.fromisoformat(f["start"]), today), f"Global Predictions ({f['period']}): {f['text'][:110]}", "Outside forecast", f"status: {f['score']['status']}", "Scored, not used")
    y = sr.get("yoga")
    if y:
        for r in y["forward"]["calls"]:
            bits = [f"{SHORT[mk]} {r[mk]['call']} ({r[mk]['yoga']})" for mk in ("spx", "sensex") if r.get(mk) and r[mk].get("call") not in (None, "no call")]
            if bits:
                add(dt.date.fromisoformat(r["date"]), "Yoga claim: " + ", ".join(bits), "Outside forecast", "at chance over 2000–2026", "Scored, not used")
    for w in sr.get("bhadra", []):
        add(w["start"].astimezone(ET).date(), f"Bhadra {w['start'].astimezone(ET):%H:%M} – {w['end'].astimezone(ET):%a %H:%M ET}, {w['tone'].lower()} (touches {', '.join(w['touch']) or 'no market hours'})",
            "Bhadra (2026 document)", bh_rec(sr["doc"], w["tone"]), bh_weight(w))
    T = sr.get("tithi")
    if T:
        for x in T["spans"]:
            nm = x["name"].split(" ")[-1]
            if nm in TITHI_SPECIAL:
                s_ = dt.datetime.fromisoformat(x["start"])
                add(s_.date(), f"{x['name']} begins {s_:%H:%M ET}", "Tithi", f"{ti_rec(T, 'spx', x['tithi'], True)}; {ti_rec(T, 'sensex', x['tithi'], True)}", "Information (at chance)")
    w = sr.get("wt")
    if w:
        for x in w["sky_now"]:
            s_ = dt.datetime.fromisoformat(x["at"]).date()
            if x["end"] and dt.datetime.fromisoformat(x["end"]).date() < today:
                continue
            add(max(s_, today) if x["end"] else s_, f"{x['text']}" + (f" ({wt_when(x)})" if x["end"] else f" {dt.datetime.fromisoformat(x['at']):%H:%M ET}"),
                "Traditional timing rules", wt_record(w, x["rule"]), "Scored, not used")
    for when, r, kind in dw_events(sr):
        if kind == "sourced" or dw_notable(r):
            rec = dw_rec_both(r, kind)
            add(when.date(), (f"{r['title']} [{r['tone']}, {r['metal']}]" if kind == "sourced" else r["type"]) + f" {when:%H:%M:%S ET}",
                "Deep rule review (timed event)", rec, "PASSES" if "PASSES" in rec else "Information (no passing record)")
    return sorted(rows, key=lambda r: r[0])


def deep_load():
    p = OUT / "deep_rule_review_ET.json"
    if not p.exists():
        return None
    R = json.load(open(p))
    out = dict(made=R["made"], metals={})
    for m, M in R["metals"].items():
        top = [dict(type=r["type"], family=r["family"], p=r["p"], q=r["q"], all=r["all"], h1=r["2000-2013"], h2=r["2013-2026"])
               for r in M["rules"] if r["family"] != "outside" and r["q"] is not None][:6]
        out["metals"][m] = dict(summary=M["summary"], wf=M["walk_forward"]["overall"], top=top)
    return out


def dw_events(sr):
    """(ET datetime, row, kind) for every event in the frozen week files."""
    for w in sr.get("weeks", []):
        for r in w["events"]:
            yield dt.datetime.fromisoformat(r["time_UTC"]).replace(tzinfo=dt.timezone.utc).astimezone(ET), r, r["family"]
        for r in w["sourced_beginning"]:
            t = dt.datetime.strptime(r["start_ET"][4:24], "%d %b %Y %H:%M:%S").replace(tzinfo=ET)
            yield t, r, "sourced"


def dw_notable(r):
    k = r["type"]
    if " pada " in k:
        return False
    return "Moon" not in k or k.startswith("Tithi 15") or k.startswith("Sun-Moon opposition")


def dw_rec(rec, sourced=False):
    if not rec:
        return "no 26-year record"
    if rec["q"] is None:
        return f"too few cases ({rec['n']})"
    return (f"{'right' if sourced else 'up'} {rec['rate']}% vs {rec['base']}%, q {rec['q']:.2f}") + (" PASSES" if rec["passes"] else "")


def dw_rec_both(r, kind):
    if kind == "sourced":
        return f"{r['metal']}: " + dw_rec(r["record"], True)
    return "; ".join(f"{m} {dw_rec(r['record'][m])}" for m in ("gold", "silver"))


def dw_line(sr, d):
    ev = [(t, r, k) for t, r, k in dw_events(sr) if t.date() == d]
    if not ev:
        return ""
    keep = [(t, r, k) for t, r, k in ev if k == "sourced" or dw_notable(r)]
    bits = [f"{E((r['title'] + ' [' + r['tone'] + ', ' + r['metal'] + ']') if k == 'sourced' else r['type'])} {t:%H:%M:%S} "
            f"<span class='s'>({E(dw_rec_both(r, k))})</span>" for t, r, k in keep]
    npass = sum("PASSES" in dw_rec_both(r, k) for t, r, k in ev)
    return (f"<b>Timed events</b> ({len(ev)} today, {'none' if not npass else npass} with a passing 26-year record): " + "; ".join(bits)
            + " <span class='s'>(Moon pada and Moon aspect times in <a href='#deep'>the deep review</a>)</span>")


def deep_html(sr):
    dp = sr["deep"]
    o = ["<h2 id='deep'>Deep rule review: every rule, timed exactly (19 Dec 2026)</h2>",
         "<p class='s'>Your request: every rule we have and the nakshatra and zodiac-sign work, combined, with exact times. Pool: every sourced rule (TA, KD, the 2026 document, "
         "Brihat Samhita, your notes U1–U4 and karaka rules K-B1–K-S5) plus research features: the Moon, Sun, Mercury, Venus and Mars entering each nakshatra, pada and sign; "
         "Jupiter, Saturn and Rahu entering each sign; each tithi's start; exact Tajika aspects (0/60/90/120/180°); yuti, samasaptaka and the special drishti of Mars, Jupiter "
         "and Saturn as they begin; stations. Outside ideas (minor angles, Uranus, Neptune, Pluto) are scored in their own family. Each event is timed to the second; the "
         "outcome is the 5-session move from the last close before it (FLAT under 0.5%), against the same Nov–Nov year's rate, 20 Nov 2000 – 20 Nov 2026, with "
         "Benjamini–Hochberg correction. Built by tools/deep_rule_review.py.</p>",
         "<div class='wrap'><table><thead><tr><th>Metal</th><th>Family</th><th class='n'>Tested</th><th class='n'>Pass</th><th class='n'>p &lt; 0.05</th>"
         "<th class='n'>Chance gives</th><th class='n'>Lowest q</th></tr></thead><tbody>"]
    for m, x in dp["metals"].items():
        for fam in ("sourced", "research", "outside"):
            s_ = x["summary"][fam]
            o.append(f"<tr><td>{m.title()}</td><td>{fam}</td><td class='n'>{s_['tested']}</td><td class='n'>{len(s_['passing'])}</td><td class='n'>{s_['p_below_05']}</td>"
                     f"<td class='n'>{s_['expected_by_chance']}</td><td class='n'>{s_['min_q']}</td></tr>")
        wf = x["wf"]
        o.append(f"<tr><td>{m.title()}</td><td>walk-forward vote, Nov 2013 – Nov 2026</td><td class='n' colspan='5'>{wf['eq']['calls']} calls, right {wf['eq']['right']}% "
                 f"vs {wf['eq']['chance']}% chance (p {wf['eq']['p_one']}); z-weighted {wf['zw']['right']}% vs {wf['zw']['chance']}%</td></tr>")
    o.append("</tbody></table></div><div class='callout'><b>Reading:</b> nothing passes on either metal, the count below p 0.05 is what chance gives, and rules picked "
             "from earlier years do not beat chance later. Strongest records (not significant after correction): "
             + "; ".join(f"{m}: " + ", ".join(f"{E(r['type'])} ({r['all']['rate']}% vs {r['all']['base']}%, {r['all']['n']} cases, q {r['q']:.2f})" for r in x["top"][:4])
                         for m, x in dp["metals"].items()) + ".</div>")
    for w in sr.get("weeks", []):
        o.append(f"<h3>Timed events, {E(w['week'])} (frozen {E(w['made'])})</h3><p class='s'>Sessions (CME, {E(w['session_source'])}): "
                 + ", ".join(f"{E(s_['date'])} {E(s_['open_ET'])} – {E(s_['close_ET'])}" for s_ in w["sessions"])
                 + f". None of these events has a passing record. Scored after the last exit close: {E(max((r['exit_close'] or '') for r in w['events']))}. "
                 f"Time check: {E(w['pass2']['note'])}</p>")
        o.append("<div class='wrap'><table><thead><tr><th>ET</th><th>Event</th><th>Kind</th><th>Where</th><th>Counts from close → 5 sessions</th>"
                 "<th>Gold, 26 years</th><th>Silver, 26 years</th><th class='n'>Time check</th></tr></thead><tbody>")
        moon = []
        for r in w["events"]:
            t = dt.datetime.fromisoformat(r["time_UTC"]).replace(tzinfo=dt.timezone.utc).astimezone(ET)
            d2 = r["pass2_diff_s"]
            row_ = (f"<tr><td class='n'>{t:%a %d %b %H:%M:%S}</td><td>{E(r['type'])}</td><td class='s'>{E(r['family'])}</td><td class='s'>{E(r['where'])}</td>"
                    f"<td class='s'>{E(r['entry_close'] or '–')} → {E(r['exit_close'] or '–')}</td><td class='s'>{E(dw_rec(r['record']['gold']))}</td>"
                    f"<td class='s'>{E(dw_rec(r['record']['silver']))}</td><td class='n'>{'–' if d2 is None else (f'±{abs(d2) / 60:.0f} min' if abs(d2) >= 60 else f'{abs(d2):.0f} s')}</td></tr>")
            (o if dw_notable(r) else moon).append(row_)
        o.append("</tbody></table></div>")
        o.append(f"<details class='sub'><summary>Moon entries (nakshatra, pada, sign) and Moon aspects ({len(moon)})</summary><div class='wrap'><table><thead><tr><th>ET</th><th>Event</th><th>Kind</th>"
                 "<th>Where</th><th>Counts from close → 5 sessions</th><th>Gold, 26 years</th><th>Silver, 26 years</th><th class='n'>Time check</th></tr></thead><tbody>"
                 + "".join(moon) + "</tbody></table></div></details>")
        o.append("<div class='wrap'><table><thead><tr><th>Begins (ET)</th><th>Sourced rule</th><th>Metal</th><th>Tone</th><th>Counts from close → 5 sessions</th><th>26-year record</th></tr></thead><tbody>")
        for r in w["sourced_beginning"]:
            o.append(f"<tr><td class='n'>{E(r['start_ET'][:24])}</td><td>{E(r['title'])}</td><td>{E(r['metal'])}</td><td>{E(r['tone'])}</td>"
                     f"<td class='s'>{E(r.get('entry_close') or '–')} → {E(r.get('exit_close') or '–')}</td><td class='s'>{E(dw_rec(r['record'], True))}</td></tr>")
        o.append("</tbody></table></div><p class='s'>Already running into the week: "
                 + "; ".join(f"{E(r['title'])} [{E(r['tone'])}, {E(r['metal'])}] ({E(r['verdict'])})" for r in w["sourced_running"])
                 + ". Built by tools/deep_rule_week.py; the file is not rewritten once its week starts.</p>")
    return "".join(o)


def findings_html(sr, track, days, today, b):
    lab, md = oos_numbers(sr)
    wf = {mk: (track["cp"]["markets"][mk]["walk_forward"]["up5"]["kept"] or track["cp"]["markets"][mk]["walk_forward"]["up5"]["all"])["hit"] for mk in MKS}
    keep = next((r.get("keep", []) for r in sr["nov"]["recommendations"] if r["id"] == "big_days"), []) if sr.get("nov") else []
    eng, bt = sr.get("engine"), sr["bt"]
    y, w = sr.get("yoga"), sr.get("wt")
    o = [f"<h2 id='all'>All findings in one place, {today:%d %b} – {b:%d %b %Y}</h2>",
         "<div class='callout'><b>Bottom line.</b><ul>"
         "<li>Tested out of sample, <b>nothing we have beats chance on direction</b> for any market: not our rule tables, not the combined model, not Solar return's daily rule, "
         "and none of the outside forecasts (Global Predictions, the FinAstrology11 yogas and everything built on them, the five traditional timing rules).</li>"
         "<li><b>What survived a clean test is about volatility, not direction:</b> " + (big_sentence(sr["nov"], keep).replace("<b>Big days:</b> in", "in") if sr.get("nov") else "–") + "</li>"
         "<li><b>Treat every label, probability and call below as a leaning.</b> Judge any call against chance for the same up/down mix, not against 50%.</li>"
         "<li>Each section below holds the detail; this one collects the verdicts and every dated item from now to the end of the year.</li></ul></div>"]
    # every method and claim
    o.append("<h3>Every method and claim tested</h3><div class='wrap'><table><thead><tr><th>Method or claim</th><th>Kind</th><th>Best test</th><th>Use here</th></tr></thead><tbody>")

    def row(name, kind, result, use, link):
        o.append(f"<tr><td><b>{name}</b>{f' <a class=s href=#{link}>details</a>' if link else ''}</td><td class='s'>{kind}</td><td class='s'>{result}</td><td>{use}</td></tr>")
    if lab:
        row("Signal-table labels", "Our rules (TA, KD, 2026 document, your notes, Brihat Samhita)",
            "Clean walk-forward 2013–2026, right vs chance: " + ", ".join(f"{SHORT[mk]} {lab[mk]['hit']}% vs {lab[mk]['exp']}%" for mk in MKS), "Shown; Low labels grey (leans)", "spans")
        row("Combined model (chance of a rise over 5 sessions)", "Our rules, combined",
            "Out of sample: " + ", ".join((f"{SHORT[mk]} {md[mk]['hit']}% vs {md[mk]['exp']}%" if md[mk]["n"] else f"{SHORT[mk]} no calls") for mk in MKS), "Shown, not coloured", "trust")
    else:
        row("Combined model", "Our rules, combined", "2013–2026: " + ", ".join((f"{SHORT[mk]} {wf[mk]}%" if wf[mk] is not None else f"{SHORT[mk]} baseline only") for mk in MKS), "Shown as a lean", "trust")
    if sr.get("nov"):
        row("November 2026 review", "Scored month", "November scored about what chance gives; see the review for every method", "Changed how labels and the model are shown", "nov")
    row("Big-day volatility factors", "Our rules", big_sentence(sr["nov"], keep) if sr.get("nov") else "–", "Clean factors only", "bigclean")
    sr_res = f"Daily rule 1928–2026: bullish calls right {bt['Bullish']['d5']}%, bearish {bt['Bearish']['d5']}% over 5 sessions; the S&amp;P rose over {bt['_base']['up5']}% of 5-session spans"
    if eng:
        sr_res += "; monthly models " + ", ".join(f"{m} {eng['models'][m]['all']['hit']}% vs always-bullish {eng['models'][m]['all']['always_bull']}%" for m in "ABCD")
    row("Solar return (NYSE monthly solar returns)", "Vedic source you shared", sr_res, "Shown with its record (lean)", "sr")
    jo = sr.get("jan_outlook")
    row("Paap Kartari: Jupiter (B117) and Mercury (B116)", "2026 document", E(jo["headline"]) if jo else "see January 2027", "Lean; detail in January 2027", "jan")
    row("2026 document, December table", "Vedic source", "each item with its 2000–2026 record in the day cards", "Shown with records", "doc")
    row("Brihat Samhita (Iyer), Tajika Nilakanthi, Hayanaratna", "Vedic sources added 27 Nov", "every computable rule backtested; none holds after correction", "Shown as information", "ns")
    row("Gold: Jupiter's afflictions in past crashes", "Your note", "positions mostly right, but “Jupiter afflicted” holds in 69% of all months; Jupiter–Saturn trine at 3 of 8 crash peaks (16% of months)",
        "Watch windows only", "gjc")
    row("Model v1.0 (Brihat Samhita Ch.41 + Shadbala)", "Vedic source", "gold only; silver has no sign in Ch.41 (“Insufficient data”)", "Gold layer", "days")
    row("Vimshottari dashas (NYSE, USA)", "Vedic", "tested at every level and as classical combinations: no S&amp;P edge", "Parked (your decision)", "trust")
    gst = collections.Counter(f["score"]["status"] for f in sr["gp"]["forecasts"])
    row("Global Predictions", "Outside forecast (WhatsApp)", "calls so far: " + ", ".join(f"{v} {E(k)}" for k, v in gst.items()) + "; Full Moon near Uranus: more sharp reversals since 1977 (a lead)",
        "Scored, not used", "gp")
    if y:
        L = y["long"]
        row("FinAstrology11 yoga claim (65–74%)", "Outside forecast (X post)",
            f"2000–2026: S&amp;P {_hv(L['spx']['main']['all'])} of {L['spx']['main']['all']['n']}, Sensex {_hv(L['sensex']['main']['all'])} of {L['sensex']['main']['all']['n']}; "
            "65–74% only in the Sensex's last 12 months", "Scored, not used", "yoga")
    T = sr.get("tithi")
    if T:
        c = T["consistency"]
        row("Tithi (all 30, at local sunrise; groups, Ekadashi, Purnima, Amavasya, paksha)", "Panchang element, tested by us",
            f"60 tests, lowest BH q {T['lowest_q']['q']}; {c['consistent']} tithis lean the same way on both markets in both halves vs {c['shuffled_mean']} by luck; "
            "walk-forward: " + "; ".join(f"{SHORT[mk]} {s['hit']}% vs {s['chance']}%" for mk, s in T["walk_forward"]["scores"].items() if s.get("n")),
            "Shown with records (information)", "tithi")
    gk = sr.get("gk")
    if gk:
        nc = gk["net_call"]["all"]
        row("Gold karaka rules (Sun, Jupiter, Mars; 6 bullish, 5 bearish)", "Your note (9 Dec 2026)",
            f"each rule at chance on COMEX gold 2000–2026 (lowest BH q {gk['lowest_q']['q']:.2f}); as one net score {nc['hit']}% vs {nc['chance']}%", "Shown in the day cards with records", "goldk")
    mt = sr.get("mt")
    if mt:
        nw = sum(x["result"].startswith("wrong") for x in mt["days"])
        row("Where the calls went wrong (every planetary state on during a miss, in our rules or not)", "Miss tracker",
            f"{nw} wrong gold / silver calls in December; " + ", ".join(f"{len(r)} {m} states tested" for m, r in mt["candidates"].items())
            + (f"; watch list: {'; '.join(w['state'] for w in mt['watch'])}" if mt["watch"] else "; none beats chance (every BH q above 0.10)"),
            "Tracked; nothing added (a rule needs a source)", "misses")
    gt = sr.get("gt")
    if gt:
        mh = gt["strategies"]["label_mh"]
        row("Gold trading test (our gold calls traded with costs, Aurum engine)", "Trading test",
            f"Moderate/High gold labels: $100,000 → ${mh['final']:,}, worst fall {abs(mh['worst_drop_pct']):.0f}%, better than {mh['chance']['share_beaten']:.0f}% of look-alikes, "
            "good in both halves; karaka rules good before 2020 only; everyday labels and model v1 no better than luck",
            "Paper-trade the Moderate/High gold calls", "goldtrade")
    cv = sr.get("cov")
    if cv:
        tt = cv["totals"]
        row("2026 document: every December entry (all tables)", "Vedic source",
            f"{sum(tt.values())} rows: {tt.get('rule', 0)} in the day cards with records, {tt.get('sky', 0)} as sky changes, {tt.get('document', 0)} added from the document "
            f"(vedh tables, Chandra Rahu Vedh, turning days; {cv['checks']['agree']} of {cv['checks']['compared']} match our ephemeris), {tt.get('missing', 0)} missing; "
            f"Chandra Rahu Vedh {cov_rec(cv)}", "Shown on their days", "doc26all")
    ng = sr["doc"]["tests"][BH_TEST["Negative"]]
    row("Bhadra (Vishti karana), the 2026 document's sec-142 tone rule", "2026 document",
        f"tone rule reproduces the document's table ({sr['doc']['validation']['agree']}/{sr['doc']['validation']['matched']}); positive Bhadra at chance; negative Bhadra "
        f"Sensex {ng['sensex']['all']['hit_rate']}% vs {ng['sensex']['all']['base_rate']}% (p {ng['sensex']['all']['p_value']}, both halves), S&amp;P at chance; no extra big days",
        "Lean (Sensex, negative only); shown in every day card", "bhadra")
    if sr.get("yf"):
        row("Yoga claim follow-ups (consistency, Sun and Moon, November pairs, 60-day windows, fine positions, Vedic combinations)", "Our tests of the claim",
            "nothing crosses 60% out of sample; Saubhagya on Fridays is the one cell still above it (66.7% of 24, p 0.41)", "Watch only", "yf")
    if w:
        row("Five traditional timing rules (lunar cycle, Mercury retrograde, Mars hard aspects, stations and ingresses)", "Outside (Western-style)",
            f"{w['family']['tests']} tests, lowest BH q {w['family']['lowest'][0]['bh_q']}; Mars–Saturn/Uranus came with quieter markets", "Scored, not used", "wt")
    dp = sr.get("deep")
    if dp:
        g, sv = dp["metals"]["gold"], dp["metals"]["silver"]
        row("Deep rule review: every sourced rule and research feature (nakshatra, pada, sign entries, tithi, Tajika aspects, drishti, stations), timed exactly",
            "Our rules + research (outside ideas separate)",
            "; ".join(f"{m}: {x['summary']['sourced']['tested'] + x['summary']['research']['tested']} tested, "
                      f"{len(x['summary']['sourced']['passing']) + len(x['summary']['research']['passing'])} pass "
                      f"(p &lt; 0.05: {x['summary']['sourced']['p_below_05'] + x['summary']['research']['p_below_05']} vs "
                      f"{x['summary']['sourced']['expected_by_chance'] + x['summary']['research']['expected_by_chance']:.0f} by chance); walk-forward vote "
                      f"{x['wf']['eq']['right']}% vs {x['wf']['eq']['chance']}% chance" for m, x in (("gold", g), ("silver", sv))),
            "Information; each week's timed events listed", "deep")
    row("Nitya Yoga Research Engine (gold)", "Our engine testing the yoga claim on gold",
        "GC=F daily 2015–2026: 48.8% of 850 vs 49.3% chance (test period 46.6%); hourly 2024–2026: 46–48% at every horizon; lowest BH q 0.86; spot XAUUSD minute data unreachable here",
        "Dashboard only (reports/nitya_yoga_dashboard.html)", None)
    o.append("</tbody></table></div>")
    # outlook from our own rules
    o.append(f"<h3>Our own rules from {today:%d %b} to {b:%d %b}</h3><div class='wrap'><table><thead><tr><th>Market</th><th class='n'>Sessions</th><th>Labels</th>"
             "<th class='n'>Average chance of a rise over 5 sessions</th><th class='n'>Normal rate</th></tr></thead><tbody>")
    for mk in MKS:
        c, n, p5, b5 = _lab_counts(days, mk, today)
        labs = ", ".join(f"{k[0]}{(' ' + k[1]) if k[1] else ''} {v}" for k, v in sorted(c.items(), key=lambda kv: -kv[1]))
        o.append(f"<tr><td>{NAME[mk]}</td><td class='n'>{n}</td><td class='s'>{E(labs)}</td><td class='n'>{f'{p5:.1f}%' if p5 is not None else '–'}</td>"
                 f"<td class='n'>{f'{b5:.1f}%' if b5 is not None else '–'}</td></tr>")
    o.append("</tbody></table></div><p class='s'>Published labels are descriptive. Prospective forecasts have no verified hit rate. The signal spans and the calendar show them day by day.</p>")
    # every dated item
    o.append(f"<h3>Every dated item, {today:%d %b} – {b:%d %b} (ET)</h3><div class='wrap'><table><thead><tr><th>Date</th><th>What</th><th>From</th><th>Record</th><th>Weight</th></tr></thead><tbody>")
    for d, what, src, rec, wt in watch_rows(days, sr, today, b):
        o.append(f"<tr><td class='n'><a href='#d{d}'>{d:%a %d %b}</a></td><td>{E(what)}</td><td class='s'>{E(src)}</td><td class='s'>{E(rec)}</td><td class='s'>{E(wt)}</td></tr>")
    o.append("</tbody></table></div><p class='s'>The day cards carry each day's full detail. Items marked “Scored, not used” are outside forecasts: they are tracked and scored, "
             "never added to our rules.</p>")
    return "".join(o)


def trust_html(track, sx, review=None):
    cp = track["cp"]["markets"]
    o = ["<h2 id='trust'>Track record</h2><div class='wrap'><table><thead><tr><th>Market</th><th class='n'>2013–2026 walk-forward, 5 sessions</th>"
         + ("<th class='n'>Clean walk-forward 2013–2026, that day, vs chance</th>" if review else "")
         + "<th class='n'>Last 60 days (to 23 Nov), 5 sessions</th><th class='n'>1–23 Nov, all methods, same day</th><th class='n'>1–23 Nov, all methods, 5 sessions</th><th class='n'>Market up, 1–23 Nov</th></tr></thead><tbody>"]
    CL = {"spx": "Model call (2+ points from normal), all layers",
          "sensex": "Model call (2+ points from normal), all layers",
          "gold": "Model call (2+ points from normal), all layers", "silver": "Model call (2+ points from normal), all layers"}
    nov = track["nov"]["score"]
    for mk in MKS:
        w = cp[mk]["walk_forward"]["up5"]["kept"] or cp[mk]["walk_forward"]["up5"]["all"]
        w60 = cp[mk]["window"]["up5"]["all"]
        pl = nov["pooled"].get(mk, {})
        up = nov["ups"].get(mk, [0, 0, 0, 0])
        cw = review["tuning"]["model"][mk]["rows"][CL[mk]] if review else None
        o.append(f"<tr><td>{NAME[mk]}</td><td class='n'>{str(w['hit'])+'%' if w['hit'] is not None else 'No hit rate'} ({w['calls_up'] + w['calls_down']} calls)</td>"
                 + (f"<td class='n'>{cw['hit']}% vs {cw['exp']}% ({cw['n']} calls)</td>" if cw and cw['n'] else ("<td>No calls</td>" if review else ""))
                 + f"<td class='n'>{'–' if w60['hit'] is None else str(w60['hit']) + '% of ' + str(w60['calls_up'] + w60['calls_down'])}</td>"
                 f"<td class='n'>{round(pl['d1_right'] / pl['d1_calls'] * 100) if pl.get('d1_calls') else '–'}%</td><td class='n'>{round(pl['d5_right'] / pl['d5_calls'] * 100) if pl.get('d5_calls') else '–'}%</td>"
                 f"<td class='n'>{up[0]} of {up[1]} days</td></tr>")
    o.append("</tbody></table></div><p>Retrospective validation. Individual layers were selected in 2010–2012 before validation. "
             "The index signal tables are display only. Sensex shows its training frequency until independent inputs are available.</p>")
    o.append("<h3>What did not work and is not used</h3><ul class='s'><li>Dashas at every level and as classical combinations (0 of 132 tests held): parked.</li>"
             "<li>Solar return monthly chart indications (1,186 months: no edge); its daily rules apart from Jupiter sextile Venus: at chance.</li>"
             "<li>Most catalogue rules on market direction: at chance after multiple-testing correction (see the tables' “supported” filter).</li></ul>")
    return "".join(o)


LAST_DAY = dt.date(2027, 1, 31)        # the Solar return months gather() computes end in February 2027


def parse_range(argv):
    """START and END from the command line (default 24 Nov - 31 Dec 2026), checked before the build."""
    try:
        a = dt.date.fromisoformat(argv[1]) if len(argv) > 1 else dt.date(2026, 11, 24)
        b = dt.date.fromisoformat(argv[2]) if len(argv) > 2 else dt.date(2026, 12, 31)
    except ValueError as ex:
        raise SystemExit(f"dates must be YYYY-MM-DD: {ex}") from None
    if b < a:
        raise SystemExit(f"END {b} is before START {a}")
    if b > LAST_DAY:
        raise SystemExit(f"END {b} is after {LAST_DAY}: the Solar return months this page computes end in February 2027")
    return a, b


def main():
    a, b = parse_range(sys.argv)
    res, sr, track, FD = gather(a, b)
    checks = verify(res, sr, a, b)
    generated = dt.datetime.now(ET).strftime("%d %b %Y %H:%M ET")
    html_ = page(res, sr, track, checks, a, b, generated)
    checks.append(rule_record_check(res["days"], html_))
    sc = scan_text(html_)
    checks.append(dict(name="Naming: “Solar return”, never “author”", ok=sc["author"], detail="whole page scanned"))
    checks.append(dict(name="Dashas parked: no dasha blocks", ok=sc["dasha_blocks"], detail="whole page scanned"))
    html_ = page(res, sr, track, checks, a, b, generated)
    stem = f"calendar_{a}_to_{b}_ET"
    (OUT / f"{stem}.html").write_text(html_, encoding="utf-8")
    json.dump(dict(start=str(a), end=str(b), generated=generated, checks=checks, days=res["days"],
                   solar_return=dict(months=sr["months"], daily={str(k): v for k, v in sr["daily"].items()}, episodes=sr["episodes"], backtest=sr["bt"])),
              open(OUT / f"{stem}.json", "w"), indent=1, default=str)
    for c in checks:
        print(("PASS " if c["ok"] else "FAIL ") + c["name"] + " — " + c["detail"])
    print("wrote", stem, round(len(html_) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
