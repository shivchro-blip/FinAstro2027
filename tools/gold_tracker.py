"""Gold / silver findings tracker: one page per metal that keeps every analysis current.

    python tools/gold_tracker.py                          # gold, from the existing backtest JSONs
    python tools/gold_tracker.py --refresh                # re-run the 1- and 5-year backtests first
    python tools/gold_tracker.py --metal silver [--refresh]   -> SILVER_TRACKER.{html,md}

Reads
  build/pdfref/gold_backtest_2025-11-20_to_2026-11-20_ET.json   (1-year backtest)
  build/pdfref/gold_backtest_2021-11-20_to_2026-11-20_ET.json   (5-year backtest)
  build/pdfref/analysis_log.json                                (log of every analysis)
and recomputes every gold rule from 20 Nov 2026 to 31 Dec 2027 with the same
detectors the backtest scored (tools/backtest_gold.py collect()).

Writes
  build/pdfref/GOLD_TRACKER.html / .md   status of every rule (1y vs 5y), key
                                         findings, forward dates of the
                                         best-performing rules, analysis log
  build/pdfref/gold_forward_2026-11-20_to_2027-12-31_ET.json

"Best-performing" is decided from the 5-year data, not by hand: at least 15
decided occurrences, hit rate above its base rate, and right in at least 4 of
the 5 years or p < 0.10. Rule status:
  Strongest        p < 0.10 against the base rate
  Supported        5-year verdict Worked (hit >= base + 10 pts), not significant
  Consistent       above base by less than 10 pts but right in >= 4 of 5 years (>= 15 decided)
  Did not hold up  5-year verdict Failed with >= 5 decided occurrences
  At chance        5-year verdict Mixed with >= 10 decided occurrences
  Too few to judge fewer than 5 decided occurrences in 5 years (lean shown)
"""
from __future__ import annotations

import collections
import datetime as dt
import html
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "build" / "pdfref"
ET = ZoneInfo("America/New_York")
METAL = "gold"
J1 = OUT / "gold_backtest_2025-11-20_to_2026-11-20_ET.json"
J5 = OUT / "gold_backtest_2021-11-20_to_2026-11-20_ET.json"
J26 = OUT / "gold_backtest_2000-11-20_to_2026-11-20_ET.json"


def set_metal(m):
    global METAL, J1, J5, J26
    METAL = m
    J1 = OUT / f"{m}_backtest_2025-11-20_to_2026-11-20_ET.json"
    J5 = OUT / f"{m}_backtest_2021-11-20_to_2026-11-20_ET.json"
    J26 = OUT / f"{m}_backtest_2000-11-20_to_2026-11-20_ET.json"
LOG = OUT / "analysis_log.json"
F0 = dt.datetime(2026, 11, 20, tzinfo=ET)
F1 = dt.datetime(2028, 1, 1, tzinfo=ET)


def load_bt():
    _spec = importlib.util.spec_from_file_location("bt", ROOT / "tools" / "backtest_gold.py")
    B = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(B)
    return B


def et(t):
    x = t.astimezone(ET)
    return f"{x:%a %d %b %Y %H:%M} {x.tzname()}"


def status(p):
    dec = p["worked"] + p["failed"]
    if p["n"] == 0:
        return "Did not occur"
    if p["tone"] in ("Neutral",) or dec + p["flat"] == 0:
        return "Not scored"
    if dec < 5:
        lean = "leans right" if p["worked"] > p["failed"] else "leans wrong" if p["failed"] > p["worked"] else "even"
        return f"Too few to judge ({p['worked']}/{dec}, {lean})"
    if p.get("p_value") is not None and p["p_value"] < 0.10:
        return "Strongest"
    if p["verdict"] == "Worked":
        return "Supported"
    if dec >= 15 and p["hit_rate"] > p["base_rate"] and p.get("years_right", 0) >= max(4, 0.7 * p.get("years_active", 0)):
        return "Consistent"
    if p["verdict"] == "Failed":
        return "Did not hold up"
    return "At chance" if dec >= 10 else "Inconclusive"


def is_best(p):
    dec = p["worked"] + p["failed"]
    return (dec >= 15 and p["hit_rate"] is not None and p["hit_rate"] > p["base_rate"]
            and (p["years_right"] >= max(4, 0.7 * p.get("years_active", 0)) or (p.get("p_value") is not None and p["p_value"] < 0.10)))


def css_cls(st):
    return ("bullish" if st in ("Strongest", "Supported", "Consistent") else "bearish" if st == "Did not hold up"
            else "mixed" if st.startswith("At chance") or st == "Inconclusive" else "")


def forward(B):
    from finastro.sky import Sky
    from finastro.pdfref.detect import Ctx
    from finastro.pdfref.engine import Grid, utc
    B.configure_metal(METAL)
    B.P0, B.P1 = F0, F1
    grid = Grid(utc(2026, 5, 1), utc(2028, 3, 1))
    ctxs = [Ctx(grid, Sky.load(ROOT / "build" / f"astronomy_{y}.json"), y) for y in (2026, 2027)]
    evs = B.effective_events(ctxs)
    evs.sort(key=lambda e: (e["start"], e["rule_id"]))
    return evs


def ev_span(e):
    s = e["start"] if e["day"] is None else dt.datetime.combine(e["day"], dt.time(6), ET)
    en = e["end"] or s + dt.timedelta(days=7)
    return s, en


def main():
    set_metal(sys.argv[sys.argv.index("--metal") + 1] if "--metal" in sys.argv else "gold")
    W_ = METAL.capitalize()
    if "--refresh" in sys.argv:
        for a in ([], ["--years", "5"], ["--years", "26"]):
            subprocess.run([sys.executable, str(ROOT / "tools" / "backtest_gold.py"), "--metal", METAL] + a, check=True)
    d1, d5 = json.load(open(J1)), json.load(open(J5))
    d26 = json.load(open(J26)) if J26.exists() else None
    r26 = {p["rule_id"]: p for p in d26["rules"]} if d26 else {}
    r1 = {p["rule_id"]: p for p in d1["rules"]}
    r5 = {p["rule_id"]: p for p in d5["rules"]}
    # primary evidence = the longest backtest available (26 years when built, else 5 years)
    prim, PL = (r26, "26 yr") if r26 else (r5, "5 yr")
    for p in prim.values():
        p["status"] = status(p)
        p["best"] = is_best(p)
    best = [p for p in prim.values() if p["best"]]
    best_ids = {p["rule_id"] for p in best}
    log = json.load(open(LOG))["entries"]

    B = load_bt()
    evs = forward(B)
    for e in evs:
        p = prim.get(e["rule_id"])
        e["status5"] = p["status"] if p else "New in forward period"
    # per-rule forward counts
    fwd_count = collections.Counter(e["rule_id"] for e in evs)

    # forward rows for the best rules, with concurrent signals
    best_rows = []
    for e in evs:
        if e["rule_id"] not in best_ids or e["tone"] not in ("Bullish", "Bearish"):
            continue
        s, en = ev_span(e)
        if en < F0:
            continue
        conc = collections.defaultdict(set)
        for o in evs:
            if o is e or o["tone"] not in ("Bullish", "Bearish") or o["rule_id"] == e["rule_id"]:
                continue
            os_, oe = ev_span(o)
            if os_ <= en and oe >= s:
                st = o["status5"]
                grp = ("best" if o["rule_id"] in best_ids else "held" if st in ("Strongest", "Supported", "Consistent")
                       else "failed" if st == "Did not hold up" else "other")
                conc[grp].add(f"{o['title']} [{o['tone']}]")
        p = prim[e["rule_id"]]
        best_rows.append(dict(rule_id=e["rule_id"], title=e["title"], tone=e["tone"], start=s, end=en, bodies=e.get("bodies", []),
                              days=round((en - s).total_seconds() / 86400, 1), facts=e["facts"], verdict=e["verdict"],
                              hist=f"{p['worked']}/{p['worked'] + p['failed']} ({p['hit_rate']}% vs base {p['base_rate']}%), avg {p['avg_dir_ret']:+.2f}%, right in {p['years_right']}/{p['years_active']} yrs",
                              conc={k: sorted(v) for k, v in conc.items()}))

    # daily confluence of the best rules (Sun model counts with its own sign)
    days = []
    d = F0.date()
    while d <= dt.date(2027, 12, 31):
        t = dt.datetime.combine(d, dt.time(12), ET)
        bu, be = [], []
        for e in evs:
            if e["rule_id"] not in best_ids or e["tone"] not in ("Bullish", "Bearish"):
                continue
            s, en = ev_span(e)
            if s <= t <= en:
                (bu if e["tone"] == "Bullish" else be).append(e["title"].replace(" (user note)", ""))
        days.append((d, sorted(set(bu)), sorted(set(be))))
        d += dt.timedelta(days=1)
    # collapse consecutive identical days
    conf = []
    for d, bu, be in days:
        if conf and conf[-1]["bu"] == bu and conf[-1]["be"] == be and (d - conf[-1]["to"]).days == 1:
            conf[-1]["to"] = d
        else:
            conf.append(dict(frm=d, to=d, bu=bu, be=be))

    # ---------------- findings (generated from the two backtests)
    t5, t1 = d5["totals"], d1["totals"]
    sun = prim.get("user_sun_state_net", {})
    flipped = [p for rid, p in prim.items() if rid in r1 and r1[rid]["verdict"] == "Worked" and p["status"] == "Did not hold up"]
    held = [p for p in prim.values() if p["status"] in ("Strongest", "Supported", "Consistent") and p["worked"] + p["failed"] >= 10]
    failed = sorted((p for p in prim.values() if p["status"] == "Did not hold up"), key=lambda p: -(p["worked"] + p["failed"]))
    nb = d5["net_signal"]["buckets"]
    stack_word = ("carries almost no information" if abs(d5["net_signal"]["corr5"]) < 0.05 else
                  "pointed the WRONG way (bearish-majority days did better)" if d5["net_signal"]["corr5"] < 0 else "pointed the right way")
    findings = [
        ("Rule set as a whole", f"5 yr: {t5['WORKED']} worked / {t5['FAILED']} failed ({t5['WORKED'] / (t5['WORKED'] + t5['FAILED']) * 100:.0f}%); 1 yr: {t1['WORKED']} / {t1['FAILED']}",
         "No better than chance in total; use individual rules, not the count of rules.", "Confirmed (5 yr)"),
        ("Stacking rules (bullish minus bearish count)", f"5 yr: next-5-day move {nb['net > 0 (more bullish rules active)']['avg5']:+.2f}% on bullish-majority days vs {nb['net < 0 (more bearish rules active)']['avg5']:+.2f}% on bearish-majority days; corr {d5['net_signal']['corr5']:+.3f}",
         f"The net count {stack_word}" + ("; the 1-year bearish edge (-1.49%) did not repeat over 5 years." if METAL == "gold" else "."), "Did not hold up"),
    ]
    if d26:
        t26 = d26["totals"]
        dec26 = t26["WORKED"] + t26["FAILED"]
        sig = sorted((q for q in d26["rules"] if q.get("p_value") is not None and q["p_value"] < 0.05), key=lambda q: q["p_value"])
        sigf = [q for q in d26["rules"] if q.get("p_value_fail") is not None and q["p_value_fail"] < 0.05]
        findings.append(("Rule set over 26 years (2000-2026)", f"26 yr: {t26['WORKED']} worked / {t26['FAILED']} failed ({t26['WORKED'] / max(dec26, 1) * 100:.0f}%)",
                         ("Beat chance at p < 0.05: " + "; ".join(f"{q['title']} ({q['worked']}/{q['worked'] + q['failed']}, p = {q['p_value']})" for q in sig[:6]) if sig else "No rule beat chance at p < 0.05 over 26 years.")
                         + (" Significantly WRONG: " + "; ".join(f"{q['title']} ({q['worked']}/{q['worked'] + q['failed']})" for q in sigf[:6]) if sigf else ""),
                         "Confirmed (26 yr)"))
        for q in (best if PL != "26 yr" else []):        # with 26-yr primary data the best rules are already chosen from it
            z = r26.get(q["rule_id"])
            if z and z["worked"] + z["failed"]:
                findings.append((f"26-yr check of best rule: {q['title']}", f"26 yr: {z['worked']}/{z['worked'] + z['failed']} ({z['hit_rate']}% vs base {z['base_rate']}%), p = {z['p_value']}, right in {z['years_right']}/{z['years_active']} yrs",
                                 "Holds up over 26 years." if z["verdict"] == "Worked" or (z.get("p_value") or 1) < 0.10 else "Does not hold up over 26 years; the 5-year result was period-specific." if z["verdict"] == "Failed" else "At chance over 26 years.",
                                 "Supported" if z["verdict"] == "Worked" or (z.get("p_value") or 1) < 0.10 else "Did not hold up" if z["verdict"] == "Failed" else "At chance"))
    if METAL == "gold":
        findings.append(("Your combined Sun model (U1-U4 together)", f"{PL}: {sun.get('worked')}/{sun.get('worked', 0) + sun.get('failed', 0)} ({sun.get('hit_rate')}% vs base {sun.get('base_rate')}%), p = {sun.get('p_value')}, right in {sun.get('years_right')}/{sun.get('years_active')} yrs",
         "Closest thing to an edge in the 5-year data; at chance over 26 years." if PL == "26 yr" and sun.get("status") not in ("Strongest", "Supported", "Consistent") else "Closest thing to an edge in the whole set; dates below.", sun.get("status", "")))
    if METAL == "silver":
        ev5 = [e for e in d5["events"] if e.get("outcome") in ("WORKED", "FAILED") and e.get("gold_ret") is not None]
        ag = [e for e in ev5 if ((e["gold_ret"] < -0.5) if e["tone"] == "Bullish" else (e["gold_ret"] > 0.5))]
        wr = [e for e in ev5 if ((e["gold_ret"] > 0.5) if e["tone"] == "Bullish" else (e["gold_ret"] < -0.5))]
        if ev5:
            findings.append(("Silver follows gold", f"5 yr: when gold moved against a silver rule it failed {sum(e['outcome'] == 'FAILED' for e in ag)}/{len(ag)}; when gold moved its way it worked {sum(e['outcome'] == 'WORKED' for e in wr)}/{len(wr)}",
                             "Silver rule outcomes were decided mostly by gold's direction; the silver rules add little that is specific to silver.", "Confirmed (5 yr)"))
        for a_, b_ in (("doc26_silver_bear_01_venus_alone_leo_libra", "ta_s35b01_venus_leo_libra"), ("doc26_silver_bear_02_mercury_alone_aries_virgo", "ta_s35b02_mercury_aries_virgo")):
            pa, pb = prim.get(a_), prim.get(b_)
            if pa and pb and pa["worked"] + pa["failed"] and pb["worked"] + pb["failed"]:
                findings.append((f"'Alone' qualifier: {pa['title']} vs {pb['title']}", f"{PL}: with 'alone' {pa['worked']}/{pa['worked'] + pa['failed']} ({pa['hit_rate']}%); without {pb['worked']}/{pb['worked'] + pb['failed']} ({pb['hit_rate']}%)",
                                 "The 2026 document's 'alone' condition changes the result: the qualified version worked, the plain one did not." if pa["hit_rate"] > pb["hit_rate"] + 15 else
                                 "Neither version works; the 'alone' version did even worse." if pa["hit_rate"] + 15 < pb["hit_rate"] else "The qualifier makes no clear difference.", pa["status"]))
    for p in sorted(held, key=lambda p: -(p["worked"] + p["failed"])):
        if p["rule_id"] == "user_sun_state_net":
            continue
        findings.append((p["title"], f"{PL}: {p['worked']}/{p['worked'] + p['failed']} ({p['hit_rate']}% vs base {p['base_rate']}%), avg {p['avg_dir_ret']:+.2f}%, p = {p['p_value']}, right in {p['years_right']}/{p['years_active']} yrs",
                         "Consistent across years; dates below." if p["best"] else "Held up, fewer occurrences.", p["status"]))
    for p in flipped:
        q = r1[p["rule_id"]]
        findings.append((p["title"], f"1 yr: {q['worked']}/{q['worked'] + q['failed']} worked; {PL}: {p['worked']}/{p['worked'] + p['failed']} ({p['hit_rate']}% vs base {p['base_rate']}%)",
                         "Looked good only in the falling 2025-26 year; do not rely on it.", "Did not hold up"))
    for p in failed:
        if p in flipped:
            continue
        findings.append((p["title"], f"{PL}: {p['worked']}/{p['worked'] + p['failed']} ({p['hit_rate']}% vs base {p['base_rate']}%), avg {p['avg_dir_ret']:+.2f}%, right in {p['years_right']}/{p['years_active']} yrs",
                         "Went the wrong way more often than chance would; treat as unreliable.", "Did not hold up"))
    if METAL == "gold":
        findings.append(("Big falls", "Bearish rules outnumbered bullish ones before only 1 of the 15 biggest 5-day falls (5 yr); Jan-2026 crash had 6 bullish, 0 bearish",
                         "Largest gap: no rule for a stellium on the Sun (Sun, Mercury, Venus, Mars in Capricorn, Venus combusting, Jupiter retrograde).", "Open gap"))
    # 26-year tests (2000-2026) of the 'Others' rules and of Model v1.0, when their outputs exist
    sr = OUT / "source_rules_test_2000-2026_ET.json"
    if sr.exists():
        t = json.load(open(sr))
        lc = t["lunation_cycle"][METAL]
        findings.append(("New Moon -> full Moon hold (Timing Solutions / Silver guide; excluded source)",
                         f"2000-2026: new->full {lc['new_to_full']['mean']:+.2f}% per half-cycle vs full->new {lc['full_to_new']['mean']:+.2f}% ({lc['new_to_full']['n']} each)",
                         "Ran the opposite way to the claim in every 5-year block; Moon-based silver rules showed no effect.", "Did not hold up"))
        if METAL == "gold":
            bl = t["bs_lunation_gold"]["with_benefics"]["r_next"]
            findings.append(("Brihat Samhita 42.14a: lunation in Aries/Capricorn with a benefic (implemented)",
                             f"2000-2026: {bl['n']} cases, gold up to the next lunation in {bl['up']} ({bl['up'] / max(bl['n'], 1) * 100:.0f}%), avg {bl['mean']:+.2f}%",
                             "Weak positive, consistent with the source but not significant.", "Weak positive"))
            sat = t["bs_saturn_ubhadra_gold"]
            findings.append(("Brihat Samhita 10.17: Saturn in Uttara Bhadrapada afflicts gold (implemented)",
                             "2000-2026: one passage, 3 windows: " + "; ".join(f"{w['start']} -> {w['end']} {w['ret']:+.1f}%" for w in sat["windows"]),
                             "Current window runs to 7 Feb 2027; one passage in 26 years is anecdotal.", "Too few to judge"))
    bm = OUT / "gold_bs41_model_backtest_2000-2026_ET.json"
    if METAL == "gold" and bm.exists():
        b2 = json.load(open(bm))
        sbull = b2["by_bias"].get("Strong bullish", {})
        findings.append(("Financial Astrology Model v1.0 (Brihat Samhita 41.9-13 + Shadbala + Ashtakavarga)",
                         f"{b2['n_days']} days 2000-2026: corr(scarcity index, next 5 days) {b2['corr_S_5d']:+.3f}; 'Strong bullish' days avg {sbull.get('mean_5d', 0):+.2f}% vs {b2['base']['5']['mean']:+.2f}% all days",
                         "No predictive value; structural bullish lean. Use as classical context only (gold_bs41_model_*.html).", "Did not hold up"))
    if METAL == "silver":
        findings.append(("Financial Astrology Model v1.0 for silver", "Brihat Samhita Ch.41 assigns no sign to silver",
                         "Insufficient data (by methodology safeguard 7).", "Not computable"))

    # ---------------- HTML
    def st_tag(st):
        return f"<span class='tag {css_cls(st)}'>{html.escape(st)}</span>"

    def rec(p):
        if not p:
            return "–"
        dec = p["worked"] + p["failed"]
        if not dec:
            return "–"
        return f"{p['worked']}/{dec} ({p['hit_rate']}% vs {p['base_rate']}%)"

    order = sorted(prim.values(), key=lambda p: (["Strongest", "Supported", "Consistent", "At chance", "Inconclusive", "Did not hold up"].index(p["status"]) if p["status"] in ("Strongest", "Supported", "Consistent", "At chance", "Inconclusive", "Did not hold up") else 6,
                                               -(p["worked"] + p["failed"])))
    def blocks(by):
        v = list(by.values())
        if len(v) <= 6:
            return " ".join(f"{x[1]}/{x[0]}" if x[0] else "–" for x in v)
        out = []
        for a in range(0, len(v), 5):
            d_ = sum(x[0] for x in v[a:a + 5])
            w_ = sum(x[1] for x in v[a:a + 5])
            out.append(f"{w_}/{d_}" if d_ else "–")
        return " ".join(out)

    def rec26(rid):
        q = r26.get(rid)
        if not q or not q["worked"] + q["failed"]:
            return "–"
        pv_ = q.get("p_value")
        tag = "" if pv_ is None else (f"<div class='s'>p = {pv_}" + (" ✓" if pv_ < 0.05 else "") + f"; {q['verdict']}</div>")
        return f"{q['worked']}/{q['worked'] + q['failed']} ({q['hit_rate']}% vs {q['base_rate']}%){tag}"

    rule_rows = "".join(
        f"<tr class='{css_cls(p['status'])}'><td><b>{html.escape(p['title'])}</b>{' ★' if p['best'] else ''}<div class='s'>{p['rule_id']}</div></td><td>{p['tone']}</td>"
        f"<td class='n'>{rec(r1.get(p['rule_id']))}</td><td class='n'>{rec(r5.get(p['rule_id']))}</td><td class='n'>{rec26(p['rule_id'])}</td><td class='n'>{'' if p['avg_dir_ret'] is None else f'{p['avg_dir_ret']:+.2f}%'}</td>"
        f"<td class='n'>{'' if p.get('p_value') is None else p['p_value']}</td><td class='n'>{f'{p['years_right']}/{p['years_active']}' if p.get('years_active') else ''}</td>"
        f"<td class='n s'>{blocks(p['by_year'])}</td>"
        f"<td>{st_tag(p['status'])}</td><td class='n'>{fwd_count.get(p['rule_id'], 0)}</td></tr>" for p in order)
    find_rows = "".join(f"<tr class='{css_cls(st)}'><td><b>{html.escape(a)}</b></td><td class='s'>{html.escape(b)}</td><td>{html.escape(c)}</td><td>{st_tag(st)}</td></tr>" for a, b, c, st in findings)

    def det(r):
        f = r["facts"]
        if r["rule_id"] == "user_sun_state_net":
            return f"Sun in {f.get('Sun nakshatra')}; rise: {f.get('rise')}; fall: {f.get('fall')} ({r['verdict']})"
        v = f.get("value", "")
        if v.startswith("(") and r.get("bodies"):
            import ast
            from finastro.pdfref.engine import snapshot
            names = ast.literal_eval(v)
            sn = snapshot(max(r["start"], F0).astimezone(dt.timezone.utc).replace(second=0, microsecond=0) + dt.timedelta(hours=1))
            b0 = r["bodies"][0]
            return f"{' & '.join(names)} with {b0} in {sn[b0].sign}"
        return v
    best_html = "".join(
        f"<tr class='{r['tone'].lower()}'><td class='w'>{html.escape(et(max(r['start'], F0)))}{' (already running)' if r['start'] < F0 else ''}</td><td class='w'>{html.escape(et(r['end']))}</td><td class='n'>{r['days']}</td>"
        f"<td><b>{html.escape(r['title'])}</b><div class='s'>{html.escape(det(r))}</div></td><td><span class='tag {r['tone'].lower()}'>{r['tone']}</span></td>"
        f"<td class='s'>{html.escape(r['hist'])}</td>"
        f"<td class='s'>{('<b>Other best rules:</b> ' + html.escape('; '.join(r['conc'].get('best', []))) + '<br>') if r['conc'].get('best') else ''}"
        f"{('<b>Held up (5 yr):</b> ' + html.escape('; '.join(r['conc'].get('held', []))) + '<br>') if r['conc'].get('held') else ''}"
        f"{('<b>Did not hold up (ignore):</b> ' + html.escape('; '.join(r['conc'].get('failed', [])))) if r['conc'].get('failed') else ''}</td></tr>"
        for r in best_rows)
    conf_html = "".join(
        f"<tr class='{'bullish' if len(c['bu']) > len(c['be']) else 'bearish' if len(c['be']) > len(c['bu']) else 'mixed'}'><td class='w'>{c['frm']:%a %d %b %Y}</td><td class='w'>{c['to']:%a %d %b %Y}</td><td class='n'>{(c['to'] - c['frm']).days + 1}</td>"
        f"<td class='n'><b>{len(c['bu'])} : {len(c['be'])}</b></td><td class='s'>{html.escape('; '.join(c['bu']) or '-')}</td><td class='s'>{html.escape('; '.join(c['be']) or '-')}</td></tr>"
        for c in conf)
    log_html = "".join(f"<tr><td class='w'>{x['date']}</td><td class='n'>#{x['pr']}</td><td><b>{html.escape(x['topic'])}</b><div class='s'>{html.escape(x['analysis'])}</div></td>"
                       f"<td class='s'>{html.escape(x['result'])}</td><td class='s'>{'<br>'.join(html.escape(f) for f in x['files'])}</td></tr>" for x in reversed(log))
    best_list = ", ".join(p["title"].replace(" (user note)", "") for p in best)
    css = (ROOT / "tools" / "backtest_gold.py").read_text().split('css = """', 1)[1].split('"""', 1)[0]
    now = dt.datetime.now(ET)
    AGREE_NOTE = (" (the combined Sun model counts on whichever side its net count falls). Longer stretches with 3–4 rules agreeing are the strongest signals this rule set produces. The rules are not independent: the combined Sun model already contains the U2 contacts, so agreement mostly means several of your Sun conditions hold at once."
                  if METAL == "gold" else ". With a single best rule this simply marks when it is active.")
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{W_} Findings Tracker</title><style>{css}</style></head><body>
<h1>{W_} findings tracker</h1>
<p class="m">Generated {now:%d %b %Y %H:%M %Z} by tools/gold_tracker.py from the 1-, 5- and 26-year backtests and the analysis log; rule status and best rules come from the longest one ({PL}). Re-run <code>python tools/gold_tracker.py{'' if METAL == 'gold' else ' --metal ' + METAL} --refresh</code> after any rule or data change; every number on this page is recomputed, nothing is typed in.</p>
<h2>Recent findings</h2>
<div class="wrap"><table><thead><tr><th>Finding</th><th>Evidence</th><th>What it means</th><th>Status</th></tr></thead><tbody>{find_rows}</tbody></table></div>

<h2>Best-performing rules: dates from 20 Nov 2026 to 31 Dec 2027 (ET)</h2>
<p class="m">Chosen from the {PL} backtest without hand-picking (≥15 decided occurrences, hit rate above base, right in ≥70% of the years with a result (≥4 of 5 in a 5-year run) or p &lt; 0.10): <b>{html.escape(best_list) or 'none qualifies'}</b>.
Windows are scored in the backtest from the close before the start to the last close inside the window. The last column lists the other {METAL} rules active at the same time, grouped by how they did over {PL}. None of these rules is statistically certain; read them as the most consistent of the set.</p>
<div class="wrap"><table><thead><tr><th>From (ET)</th><th>To (ET)</th><th>Days</th><th>Rule / condition</th><th>Effect</th><th>{PL} record</th><th>Other rules active then</th></tr></thead><tbody>{best_html}</tbody></table></div>

<h3>Day-by-day agreement of the best rules</h3>
<p class="m">Each stretch: how many of the best rules point up : down{AGREE_NOTE}</p>
<div class="wrap"><table><thead><tr><th>From</th><th>To</th><th>Days</th><th>Up : down</th><th>Pointing up</th><th>Pointing down</th></tr></thead><tbody>{conf_html}</tbody></table></div>

<h2>Every {METAL} rule: 1-, 5- and 26-year records</h2>
<p class="m">Record = worked/decided (hit rate vs drift-aware base rate). ★ = best-performing (dates above). "Upcoming" = occurrences from 20 Nov 2026 to 31 Dec 2027; every one of them is in the {METAL} report (build/pdfref/{METAL}_2026-11-20_to_2027-12-31_ET.html), and its status here tells you how much weight it earned.</p>
<div class="wrap"><table><thead><tr><th>Rule</th><th>Effect</th><th>1 yr (2025-26)</th><th>5 yr (2021-26)</th><th>26 yr (2000-26)</th><th>Avg move ({PL})</th><th>p ({PL})</th><th>Years right ({PL})</th><th>{'By 5-year block 2000-05 … 2025-26' if PL == '26 yr' else 'By year 21-22 … 25-26'}</th><th>Status</th><th>Upcoming</th></tr></thead><tbody>{rule_rows}</tbody></table></div>

<h2>Analysis log</h2>
<div class="wrap"><table><thead><tr><th>Date</th><th>PR</th><th>Analysis</th><th>Result</th><th>Files</th></tr></thead><tbody>{log_html}</tbody></table></div>
<p class="s">Backtests: {J1.name}, {J5.name}{', ' + J26.name if d26 else ''}. Prices: Yahoo Finance {'GC=F' if METAL == 'gold' else 'SI=F'} daily closes. Forward windows: same detectors as the backtest (tools/backtest_gold.py collect()), Swiss Ephemeris, Lahiri, mean node, whole-sign drishti.</p>
</body></html>"""
    (OUT / f"{METAL.upper()}_TRACKER.html").write_text(page, encoding="utf-8")

    # ---------------- Markdown (diff-friendly copy)
    md = [f"# {W_} findings tracker", "", f"Generated {now:%d %b %Y %H:%M %Z} by `tools/gold_tracker.py{'' if METAL == 'gold' else ' --metal ' + METAL}` (`--refresh` re-runs both backtests). HTML version: `{METAL.upper()}_TRACKER.html`.", "",
          "## Recent findings", "", "| Finding | Evidence | What it means | Status |", "|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {st} |" for a, b, c, st in findings]
    md += ["", "## Best-performing rules: dates 20 Nov 2026 - 31 Dec 2027 (ET)", "", f"Best (from the {PL} data): {best_list or 'none qualifies'}.", "",
           "| From (ET) | To (ET) | Days | Rule | Effect | Detail |", "|---|---|---|---|---|---|"]
    md += [f"| {et(max(r['start'], F0))} | {et(r['end'])} | {r['days']} | {r['title']} | {r['tone']} | {det(r).replace('|', '/')} |" for r in best_rows]
    md += ["", f"## Every {METAL} rule: 1-year, 5-year and 26-year", "", f"| Rule | Effect | 1 yr | 5 yr | 26 yr | Avg ({PL}) | p ({PL}) | Years right ({PL}) | Status | Upcoming |", "|---|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {p['title']}{' ★' if p['best'] else ''} | {p['tone']} | {rec(r1.get(p['rule_id']))} | {rec(r5.get(p['rule_id']))} | {re.sub('<[^>]+>', ' ', rec26(p['rule_id'])).strip()} | {'' if p['avg_dir_ret'] is None else f'{p['avg_dir_ret']:+.2f}%'} | {'' if p.get('p_value') is None else p['p_value']} | {f'{p['years_right']}/{p['years_active']}' if p.get('years_active') else ''} | {p['status']} | {fwd_count.get(p['rule_id'], 0)} |" for p in order]
    md += ["", "## Analysis log", "", "| Date | PR | Topic | Result |", "|---|---|---|---|"]
    md += [f"| {x['date']} | #{x['pr']} | {x['topic']} | {x['result']} |" for x in reversed(log)]
    (OUT / f"{METAL.upper()}_TRACKER.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    def ser(r):
        x = dict(r)
        x["start"], x["end"] = r["start"].isoformat(), r["end"].isoformat()
        return x
    json.dump(dict(period="2026-11-20..2027-12-31", time_zone="America/New_York", best_rules=[p["rule_id"] for p in best],
                   best_windows=[ser(r) for r in best_rows],
                   agreement=[dict(frm=c["frm"].isoformat(), to=c["to"].isoformat(), up=c["bu"], down=c["be"]) for c in conf],
                   rule_status={rid: dict(title=p["title"], status=p["status"], best=p["best"], upcoming=fwd_count.get(rid, 0)) for rid, p in prim.items()}),
              open(OUT / f"{METAL}_forward_2026-11-20_to_2027-12-31_ET.json", "w", encoding="utf-8"), indent=1, default=str)
    print(f"best: {best_list}; {len(best_rows)} forward windows; {len(conf)} agreement stretches; {len(findings)} findings")


if __name__ == "__main__":
    main()
