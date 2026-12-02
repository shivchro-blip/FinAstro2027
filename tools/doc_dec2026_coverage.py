"""Every December 2026 entry in the 2026 document (all sections, not only the monthly table) against the 2026 calendar
(user, 2 Dec 2026: "lot of combinations are missing").

    python tools/doc_dec2026_coverage.py          # after tools/calendar_2026.py

Reads data/source_2026.html (every section table), keeps the rows dated in December 2026 or spanning it, and looks for each
row in build/pdfref/calendar_2026-11-24_to_2026-12-31_ET.json on the row's dates (one day either side, for IST vs ET):
  * "rule"    - a rule or calendar-layer row for that section is active then, so the day card shows it with its record;
  * "sky"     - only the planetary change itself is listed (station, ingress, nakshatra or navamsa change), with no rule
                and no record;
  * "missing" - neither;
  * "not tracked" - sugar and jaggery (not one of our four markets) and the document's own errata note.
Rows of the monthly December table (pp.292-293) are matched to tools/doc_dec2026_check.py, which checks all of them.
Writes build/pdfref/doc_dec2026_coverage_ET.json.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
import sys  # noqa: E402
sys.path.insert(0, str(ROOT))
SRC = ROOT / "data" / "source_2026.html"
OUT = ROOT / "build" / "pdfref"
CAL = OUT / "calendar_2026-11-24_to_2026-12-31_ET.json"
DOC = OUT / "doc_dec2026_check_ET.json"
D0, D1 = dt.date(2026, 12, 1), dt.date(2026, 12, 31)
MON = dict(Jan=1, Feb=2, Mar=3, Apr=4, May=5, Jun=6, Jul=7, Aug=8, Sep=9, Oct=10, Nov=11, Dec=12)
MONTHLY = "2026 — Numerologically No. 1"
NOT_TRACKED = ("Sugar and Jaggery", "Errata")

# section (prefix) -> (rule pattern: rule titles, refs, calendar-layer provenance and ids; sky pattern: planetary changes)
SPEC = {
    "Sun Transgression (Sankranti)": (r"Sankranti", r"Sun enters Sagittarius"),
    "Journey of Mars": (r"Mars sign placement", r"Mars enters"),
    "Journey of Venus": (r"Venus sign placement|Venus in Leo or Libra", r"Venus enters"),
    "Journey of Jupiter": (r"Jupiter sign placement", r"Jupiter enters"),
    "Journey of Herschel": (r"Herschel sign placement", r"Uranus enters"),
    "Journey of Neptune": (r"Neptune sign placement", r"Neptune enters"),
    "Journey of Pluto": (r"Pluto sign placement", r"Pluto enters"),
    "Journey of Saturn": (r"Saturn sign placement", r"Saturn enters"),
    "Sun Ahead, Venus Behind and Mercury in the Middle": (r"Sun Ahead, Venus Behind|Mercury in middle of Sun", r"$^"),
    "Mars Jupiter in the Same Sign": (r"Mars-Jupiter conjunction \(same sign\)|Mars Jupiter in the Same Sign", r"$^"),
    "Mars Ahead of Jupiter in Same Sign": (r"Mars ahead of Jupiter|Mars-Jupiter conjunction \(same sign\)", r"$^"),
    "Jupiter in Magha, Purva Falguni": (r"Jupiter in Magha", r"$^"),
    "Rahu Nakshtra Vedh": (r"Rahu Nakshatra Vedha", r"$^"),
    "Sun Nakshtra Journey": (r"Sun Nakshtra Journey", r"Sun enters [\w ]+ nakshatra"),
    "Vargottam Mars": (r"Mars Vargottam|Vargottam Mars", r"Mars navamsa"),
    "Journey of Mercury": (r"Journey of Mercury", r"Mercury enters (Scorpio|Sagittarius)"),
    "Mercury Combust Rise Cycle": (r"Mercury combustion type|Mercury Combust Rise", r"Mercury becomes combust"),
    "Jupiter Motion": (r"Retrograde Mercury or Jupiter|Jupiter Motion", r"Jupiter stations"),
    "Jupiter in Navmansh": (r"Jupiter in Navmansh", r"Jupiter stations|Jupiter navamsa"),
    "Saturn Motion": (r"Saturn direct from retrograde|Saturn Motion", r"Saturn stations"),
    "Saturn Constellation": (r"Saturn in Uttara Bhadrapada|Saturn Constellation", r"Saturn stations"),
    "Saturn in Navmansh": (r"Saturn in Navmansh", r"Saturn stations|Saturn navamsa"),
    "Demoted and Shadow Speed of Saturn": (r"Saturn \(malefic\) faster|Demoted and Shadow", r"Saturn stations"),
    "Journey of Rahu": (r"Journey of Rahu", r"Rahu enters Capricorn"),
    "Rahu Constellation": (r"Rahu in Dhanishta \(market|Rahu Constellation", r"Rahu enters"),
    "Rahu in Navmansh": (r"Rahu in Navmansh", r"Rahu navamsa"),
    "Journey of Ketu": (r"Journey of Ketu", r"Ketu enters Cancer"),
    "Ketu Constellation": (r"Ketu Constellation", r"Ketu enters Ashlesha"),
    "Ketu in Navmansh": (r"Ketu in Navmansh", r"Ketu navamsa"),
    "Herschel Opposition with Other Planets": (r"Herschel Opposition|Mercury-Herschel 7th", r"Mercury.Uranus exact opposition"),
    "Neptune Motion": (r"Neptune Motion|Neptune stations", r"Neptune stations"),
    "Neptune in Navmansh": (r"Neptune in Navmansh", r"Neptune stations|Neptune navamsa"),
    "Pluto Constellation": (r"Pluto Constellation", r"Pluto enters"),
    "Pluto in Navmansh": (r"Pluto in Navmansh", r"Pluto navamsa"),
    "Panchak": (r"^Panchak|Panchak \(Moon|Panchak p\.", r"$^"),
    "Aindra, Vaidhrati and Vyatipat Yog in Panchak": (r"Aindra, Vaidhrati|Vyatipata yoga in Panchak|in Panchak", r"$^"),
    "Apogee Dates": (r"Apogee", r"apogee"),
    "Perigee Dates": (r"Perigee", r"perigee"),
    "Amavasya (No Moon Day)": (r"Amavasya", r"New Moon|Amavasya"),
    "Purnima (Full Moon)": (r"Purnima \(Full|Full Moon", r"Full Moon|Purnima"),
    "Chandra Darshan": (r"Chandra Darshan|Moon rise after Amavasya|Moon darshan", r"$^"),
    "Pradosh": (r"Pradosh", r"$^"),
    "Ekadashi on Friday": (r"Ekadashi on Friday", r"$^"),
    "Kshay Tithi — Shukla": (r"Kshay Tithi — Shukla|Tithi Kshay|kshay", r"$^"),
    "Vriddhi Tithi — Shukla": (r"Vriddhi Tithi — Shukla|vriddhi", r"$^"),
    "Big Volatile — Major Turning Days": (r"Big Volatile|Major Turning", r"$^"),
    "Uttra Falguni Nakshtra": (r"Uttra Falguni|uttara_phalguni", r"Uttara Phalguni"),
    "Ashtami on Tuesday / Saturday": (r"Ashtami on Tuesday|Ashtami on Saturday", r"$^"),
    "Ashtami on Monday, Thursday and Friday": (r"Ashtami on Monday", r"$^"),
    "Chaturthi — Shukla": (r"Chaturthi — Shukla|Vinayak", r"$^"),
    "Chaturthi — Krishna": (r"Chaturthi — Krishna|Sankashti", r"$^"),
    "Rahu in Dhanistha": (r"Rahu in Dhanistha p|Moon & Rahu in same nakshatra|Moon and Rahu in Same", r"$^"),
    "Moon Mars Together": (r"Moon Mars Together|Moon & Mars together", r"$^"),
    "Shani Chandra Dwidwadash": (r"Shani Chandra", r"$^"),
    "Mool Nakshtra: Mercury in Mool": (r"Mercury in Mula|Mercury in Mool", r"Mercury enters Mula"),
    "Shatbhisha on Tuesday": (r"Shatbhisha on Tuesday|Shatabhisha on Tuesday", r"$^"),
    "Mrigsira on Thursday": (r"Mrigsira on Thursday|Mrigashira on Thursday", r"$^"),
    "Shukla Trayodashi on Tuesday": (r"Trayodashi on Tuesday", r"$^"),
    "Shar — Mars, Mercury": (r"Shar \(celestial latitude\) of Mercury|Shar — Mars", r"$^"),
    "Moon Shar Parivartan": (r"Moon Shar Parivartan", r"$^"),
    "Jupiter Speed and Vedh": (r"Jupiter Speed and Vedh", r"$^"),
    "Saturn Speed and Vedh": (r"Saturn Speed and Vedh", r"$^"),
    "Neptune Speed and Vedh": (r"Neptune Speed and Vedh", r"$^"),
    "Chandra Rahu Vedh": (r"Chandra Rahu Vedh", r"$^"),
    "Venus Vedh of Moon": (r"Venus-Moon Vedha|Venus Vedh of Moon", r"$^"),
    "Mercury Vedh of Moon": (r"Mercury-Moon Vedha|Mercury Vedh of Moon", r"$^"),
    "Sun Nakshtra Vedh": (r"Sun Nakshatra Vedha|Sun Nakshtra Vedh", r"$^"),
    "Mars Nakshtra Vedh": (r"Mars Nakshatra Vedha|Mars Nakshtra Vedh", r"$^"),
    "Mercury Nakshtra Vedh": (r"Mercury Nakshatra Vedha|Mercury Nakshtra Vedh", r"$^"),
    "Venus Nakshtra Vedh": (r"Venus Nakshatra Vedha|Venus Nakshtra Vedh", r"$^"),
    "Jupiter Nakshtra Vedh": (r"Jupiter Nakshatra Vedha|Jupiter Nakshtra Vedh", r"$^"),
    "Saturn Nakshtra Vedh": (r"Saturn Nakshatra Vedha|Saturn Nakshtra Vedh", r"$^"),
    "Ketu Nakshtra Vedh": (r"Ketu Nakshatra Vedha|Ketu Nakshtra Vedh", r"Ketu enters"),
    "Neptune Nakshtra Vedh": (r"Neptune Nakshatra Vedha|Neptune Nakshtra Vedh", r"$^"),
    "Pluto Nakshtra Vedh": (r"Pluto Nakshatra Vedha|Pluto Nakshtra Vedh", r"$^"),
    "Bhadra": (r"Bhadra", r"Bhadra"),
    "Kshin (Malefic) Moon": (r"Kshin", r"$^"),
    "Total Days in Year": (r"Total Day", r"$^"),
    "Rahu or Ketu Nakshtra on a Thursday": (r"Rahu or Ketu Nakshtra on a Thursday|Rahu Kaal with a Rahu/Ketu|Rahu or Ketu nakshatra on Thursday", r"$^"),
    "Moon Mercury in the Same Navamsh": (r"Moon Mercury in the Same Navamsh|same D9", r"$^"),
    "Mars With or Aspecting Mercury": (r"Mars With or Aspecting Mercury|Mars-Mercury 4/10", r"$^"),
    "Planet Vargottam in Their Own Nakshatra": (r"Vargottam in Their Own", r"$^"),
    "When Malefic Planets Do Vedh of Punarvasu": (r"Malefic Planets Do Vedh|Vedha of Punarvasu, Pushya, Chitra or Dhanishta", r"$^"),
    "Sun Moon on the Same Degree": (r"Sun Moon on the Same Degree|Sun and Moon on the same degree", r"New Moon"),
    "Vedh by Benefics of Punarvasu": (r"Vedh by Benefics|Vedha of Punarvasu, Pushya, Chitra or Dhanishta", r"$^"),
    "Silver — Bullish Configuration": (r"Silver — Bullish|ta_s35a|doc26_silver_bull|Shukla Paksha of 16 days|Silver prophecy", r"$^"),
    "Silver — Bearish Configuration": (r"Silver — Bearish|ta_s35b|doc26_silver_bear|Venus in Leo or Libra|Moon-Venus mutual", r"$^"),
}
MONTHLY_MAP = {"Rahu does Vedh of Ashlesha, Vishaka and Shravan": r"Rahu Nakshatra Vedha", "Saturn Vehda of Purva Shada": r"Saturn Nakshtra Vedh",
               "Saturn Vehda of Hast": r"Saturn Nakshtra Vedh", "Jupiter in Magha Nakshtra": r"Jupiter in Magha",
               "Mercury and Venus both Retrograde": r"Mercury and Venus Both Retrograde",
               "Mars ahead of Jupiter in the same sign": r"Mars ahead of Jupiter|Mars-Jupiter conjunction"}


def clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def sections():
    h = SRC.read_text(encoding="utf-8", errors="ignore")
    parts = re.split(r"(<h[23][^>]*>.*?</h[23]>)", h, flags=re.S)
    cur, out = "start", []
    for p in parts:
        m = re.match(r"<h[23][^>]*>(.*?)</h[23]>", p, re.S)
        if m:
            cur = clean(m.group(1))
            continue
        rows = []
        for tb in re.finditer(r"<table.*?</table>", p, re.S):
            hdr = [clean(c) for c in re.findall(r"<th[^>]*>(.*?)</th>", tb.group(0), re.S)]
            for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", tb.group(0), re.S):
                cells = [clean(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
                if cells:
                    rows.append(dict(hdr=hdr, cells=cells))
        if rows:
            out.append((cur, rows))
    return out


def dates(txt):
    out = []
    for d, mo, y in re.findall(r"(\d{1,2})[-\s/]([A-Z][a-z]{2})[a-z]*[-\s/,]*(\d{2,4})", txt):
        if mo in MON:
            y = int(y)
            try:
                out.append(dt.date(y + 2000 if y < 100 else y, MON[mo], int(d)))
            except ValueError:
                pass
    return out


def dec_days(cells):
    """December dates a row covers. A row with a start and an end (or 'till year end') covers the span between them;
    a row listing several separate dates (e.g. Big Volatile) covers only its December dates."""
    ds = dates(" | ".join(cells))
    if not ds:
        return []
    year_end = any("year end" in c.lower() for c in cells)
    if len(ds) > 2 and not year_end:
        return sorted({d for d in ds if D0 <= d <= D1})
    lo, hi = min(ds), (D1 if year_end else max(ds))
    a, b = max(lo, D0), min(hi, D1)
    if a > b:
        return []
    return [a + dt.timedelta(days=i) for i in range((b - a).days + 1)]


def evidence(cal):
    ev = {}
    for x in cal["days"]:
        d = dt.date.fromisoformat(x["date"])
        rules = [f"{r['title']} | {r.get('refs') or ''} | {r['rule_id']}" for r in x["rules"]]
        rules += [f"{c['provenance']} | {c['rule_id']} | {c['verdict']}" for c in x["calendar"]]
        sky = [c["text"] for c in x["changes"] if not c["kind"].startswith("rule ")]
        ev[d] = (rules, sky)
    return ev


def status_of(sec, days, ev):
    spec = next((v for k, v in SPEC.items() if sec.startswith(k)), None)
    if spec is None:
        return "missing", "no matching rule in our calendar", ""
    rp, sp = re.compile(spec[0], re.I), re.compile(spec[1], re.I)
    near = sorted({d + dt.timedelta(days=k) for d in days for k in (-1, 0, 1)})
    hits = [(d, s) for d in near if d in ev for s in ev[d][0] if rp.search(s)]
    if hits:
        return "rule", hits[0][1].split(" | ")[0], hits[0][0].isoformat()
    sk = [(d, s) for d in near if d in ev for s in ev[d][1] if sp.search(s)]
    if sk:
        return "sky", sk[0][1], sk[0][0].isoformat()
    return "missing", "", ""


# ------------------------------------------------------------------ our own recomputation of what the calendar lacked
STATE = ("Journey of ", " Motion p", "Constellation (Nakshtra)", "in Navmansh (D9)", "Demoted and Shadow Speed")
BODY_OF = {"Herschel": "Uranus"}
ALIAS = {"uttrabhadrapad": "Uttara Bhadrapada", "uttarabhadrapad": "Uttara Bhadrapada", "uttrabhadrpad": "Uttara Bhadrapada", "purvabhadrapad": "Purva Bhadrapada",
         "purvafalguni": "Purva Phalguni", "uttrafalguni": "Uttara Phalguni", "purvashada": "Purva Ashadha", "uttrashada": "Uttara Ashadha",
         "kritika": "Krittika", "vishaka": "Vishakha", "jyestha": "Jyeshtha", "mool": "Mula", "shravan": "Shravana", "sharvan": "Shravana",
         "dhanistha": "Dhanishta", "shatbisha": "Shatabhisha", "shatbhisha": "Shatabhisha", "bharni": "Bharani", "hast": "Hasta", "mrigsira": "Mrigashira",
         "abhijeet": "Abhijeet", "abhijit": "Abhijeet"}


def nak_name(x):
    from finastro.pdfref.engine import NAKS
    k = re.sub(r"[^a-z]", "", x.lower().split("(")[0])
    if k in ALIAS:
        return ALIAS[k]
    for n in list(NAKS) + ["Abhijeet"]:
        if re.sub(r"[^a-z]", "", n.lower()) == k:
            return n
    return x.strip()


def ist_dt(day, hhmm):
    from zoneinfo import ZoneInfo
    m = re.match(r"(\d{1,2}):(\d{2})", hhmm or "")
    h, mi = (int(m.group(1)), int(m.group(2))) if m else (12, 0)
    return dt.datetime(day.year, day.month, day.day, h % 24, mi, tzinfo=ZoneInfo("Asia/Kolkata"))


def mid_instant(row):
    ds = [dt.date.fromisoformat(d) for d in row["days"]]
    a, b = ds[0], ds[-1]
    return ist_dt(a + (b - a) / 2, "12:00").astimezone(dt.timezone.utc)


def our_vedha(body, t):
    """Our vedha targets for body at t: TA Sarvatobhadra wheel with the 2026 labels and class doctrine (finastro/pdfref/vedha.py)."""
    from finastro.pdfref import vedha as V
    from finastro.pdfref.engine import snapshot
    pnt = snapshot(t.replace(minute=0, second=0, microsecond=0))[body]
    if body in ("Uranus", "Neptune", "Pluto"):
        cells = V.cells_2026_labels(pnt.nak28)
        side = V.R if pnt.retro else V.F
        return pnt, {side: cells[side]}, ("Retrograde" if pnt.retro else "Direct")
    tg, why = V.targets(body, pnt.nak28, pnt.retro, V.vedha_fast(body, pnt.speed, pnt.retro))
    cls = "Retrograde" if pnt.retro else "Atichari" if V.vedha_fast(body, pnt.speed, pnt.retro) else "Normal"
    return pnt, tg, cls


def check_nak_vedh(row, body):
    """Compare a printed Nakshtra Vedh row with our own residency and target."""
    c, h = row["cells"], row["header"]
    own = nak_name(c[0])
    printed = {}
    for side in ("Front", "Left", "Right"):
        if side in h and h.index(side) < len(c) and c[h.index(side)].strip():
            printed[side] = nak_name(c[h.index(side)])
    t = mid_instant(row)
    if "Start Date" in h and "Start Time" in h:
        sd = dates(c[h.index("Start Date")])
        if sd:
            t = max(ist_dt(sd[0], c[h.index("Start Time")]).astimezone(dt.timezone.utc) + dt.timedelta(hours=2),
                    dt.datetime(2026, 12, 1, 6, tzinfo=dt.timezone.utc))
    pnt, tg, cls = our_vedha(body, t)
    same_own = pnt.nak28 == own
    shift = None
    if not same_own:                       # the printed residency start differs from ours: find our entry into `own`
        from finastro.pdfref.engine import snapshot
        for k in range(1, 72 * 4):
            t2 = (t + dt.timedelta(minutes=15 * k)).replace(second=0, microsecond=0)
            if snapshot(t2)[body].nak28 == own:
                shift = round((t2 - t).total_seconds() / 3600 + 2, 1)
                pnt, tg, cls = our_vedha(body, t2 + dt.timedelta(hours=1))
                same_own = True
                break
    agree = same_own and all(tg.get(k) == v for k, v in printed.items())
    if shift is not None:
        agree = False
    return dict(starts_later_by_hours=shift, ours=f"{BODY_OF.get(body, body) if False else body} in {pnt.nak28} ({cls}): " + ", ".join(f"{k} {v}" for k, v in tg.items()),
                printed=f"{own}: " + ", ".join(f"{k} {v}" for k, v in printed.items()), agree=agree)


def check_speed(row, body):
    c = row["cells"]
    cls = next((x for x in c if x in ("Normal", "Retrograde", "Direct", "Atichari", "Fast", "Slow")), "")
    side = next((x for x in c if x in ("Front", "Left", "Right")), "")
    pnt, tg, ours = our_vedha(body, mid_instant(row))
    ours_side = "/".join(tg)
    agree = (cls in ("Retrograde",)) == pnt.retro and (not side or side in tg)
    return dict(ours=f"{ours}, vedha {ours_side}", printed=f"{cls}, vedha {side}", agree=agree)


def chandra_rahu_windows(a, b, step=dt.timedelta(minutes=20)):
    """Windows when the Moon is in one of the three nakshatras Rahu vedhas (Rahu vedhas all three sides, TA p.134 rule 1)."""
    from finastro.pdfref import vedha as V
    from finastro.pdfref.engine import snapshot
    out, cur, t = [], None, a
    while t <= b:
        s = snapshot(t)
        cells = V.cells_2026_labels(s["Rahu"].nak28)
        side = next((k for k, v in cells.items() if v == s["Moon"].nak28), None)
        key = (side, s["Moon"].nak28, s["Rahu"].nak28) if side else None
        if key != (cur[0] if cur else None):
            if cur:
                out.append(dict(side=cur[0][0], moon=cur[0][1], rahu=cur[0][2], start=cur[1], end=t))
            cur = (key, t) if key else None
        t += step
    if cur:
        out.append(dict(side=cur[0][0], moon=cur[0][1], rahu=cur[0][2], start=cur[1], end=t))
    return out


def chandra_rahu_backtest():
    """Chandra Rahu Vedh 'Bullish' (2026 document p.102) on the S&P and Sensex, 20 Nov 2000 - 20 Nov 2026, scored like every
    2026-document row (tools/backtest_market.py: 5 sessions from the session the window starts in, same-year chance)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bm_cov", ROOT / "tools" / "backtest_market.py")
    BM = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(BM)
    wins = chandra_rahu_windows(dt.datetime(2000, 11, 1, tzinfo=dt.timezone.utc), dt.datetime(2026, 11, 21, tzinfo=dt.timezone.utc), dt.timedelta(hours=1))
    evs = [dict(tone="Bullish", start=w["start"].isoformat(), end=w["end"].isoformat(), day=None) for w in wins]
    out = dict(windows=len(wins))
    for mk in ("spx", "sensex"):
        M = BM.Market(mk)
        rows = [(e, sc) for e in evs for sc in (M.score(e),) if sc]
        out[mk] = dict(all=BM.aggregate(rows, M), h1=BM.aggregate(rows, M, BM.P0, BM.SPLIT), h2=BM.aggregate(rows, M, BM.SPLIT, BM.P1))
    return out


def main():
    cal = json.loads(CAL.read_text())
    doc = json.loads(DOC.read_text())
    printed = {p["event"] for p in doc["printed"]}
    ev = evidence(cal)
    rows, seen = [], set()
    for sec, trs in sections():
        for r in trs:
            days = dec_days(r["cells"])
            if not days:
                continue
            key = (sec, tuple(r["cells"]))
            if key in seen:
                continue
            seen.add(key)
            row = dict(section=sec, header=r["hdr"], cells=r["cells"], days=[str(d) for d in days])
            own_start = min(dates(" | ".join(r["cells"])))
            if sec.startswith(MONTHLY):
                ev_name = r["cells"][0]
                row.update(status="rule" if ev_name in printed else "missing", found="2026 document December-table check (day cards)", on="")
                if ev_name == "Mercury and Venus both Retrograde":
                    row.update(status="document", found="not true in December: the document's own station tables put Mercury direct on 13 Nov and Venus on 14 Nov",
                               check=dict(ours="Mercury and Venus direct all December", printed="both retrograde 24 Oct – 11 Dec", agree=False))
                row["section"] = "Monthly table, December (pp.292–293)" if own_start >= D0 else "Monthly table, earlier months (running into December)"
            elif sec.startswith(NOT_TRACKED):
                row.update(status="not tracked", found="sugar and jaggery are not among our markets" if sec.startswith("Sugar") else "the document's errata note", on="")
            elif sec.startswith("Jupiter in Magha"):
                row.update(status="rule", found="2026 document December-table check (day cards): 'Jupiter in Magha Nakshtra'", on="")
            else:
                st, found, on = status_of(sec, days, ev)
                row.update(status=st, found=found, on=on)
                body = sec.split()[0]
                body = BODY_OF.get(body, body)
                if st != "rule" and "Nakshtra Vedh" in sec and body not in ("Sun", "Rahu", "Ketu"):
                    row.update(status="document", found="the document's vedha entry, now shown on its days", check=check_nak_vedh(row, body))
                elif st != "rule" and "Speed and Vedh" in sec:
                    row.update(status="document", found="the document's speed class and vedha side, now shown on its days", check=check_speed(row, body))
                elif st != "rule" and sec.startswith("Chandra Rahu Vedh"):
                    row.update(status="document", found="Moon in a nakshatra Rahu vedhas, now shown and backtested")
                elif st != "rule" and sec.startswith("Big Volatile"):
                    row.update(status="document", found="the document's turning-date list (method not stated; cannot be recomputed or tested), now shown")
                elif st == "missing" and any(k in sec for k in STATE):
                    row.update(status="sky", found="daily sky table (sign, nakshatra, D9, retrograde)")
            rows.append(row)
    # Chandra Rahu Vedh: our December windows against the printed ones, and the 2000-2026 record
    from zoneinfo import ZoneInfo
    IST, ET = ZoneInfo("Asia/Kolkata"), ZoneInfo("America/New_York")
    ours = chandra_rahu_windows(dt.datetime(2026, 11, 30, tzinfo=dt.timezone.utc), dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc), dt.timedelta(minutes=2))
    crv = [dict(side=w["side"], moon=w["moon"], rahu=w["rahu"], start_et=w["start"].astimezone(ET).isoformat(timespec="minutes"),
                end_et=w["end"].astimezone(ET).isoformat(timespec="minutes"), start_ist=w["start"].astimezone(IST).strftime("%d %b %H:%M"),
                end_ist=w["end"].astimezone(IST).strftime("%d %b %H:%M")) for w in ours]
    for r in rows:
        if r["section"].startswith("Chandra Rahu Vedh"):
            c = r["cells"]
            ps = ist_dt(dates(c[2])[0], c[3])
            m = min(crv, key=lambda w: abs(dt.datetime.fromisoformat(w["start_et"]) - ps))
            diff = (dt.datetime.fromisoformat(m["start_et"]) - ps).total_seconds() / 60
            r["check"] = dict(ours=f"Moon in {m['moon']} ({m['side']} vedha of Rahu in {m['rahu']}): {m['start_ist']} – {m['end_ist']} IST",
                              printed=f"{c[1]}: {c[2]} {c[3]} – {c[4]} {c[5]} IST", agree=abs(diff) <= 30, minutes=round(diff))
    summ, tot = {}, {}
    for r in rows:
        summ.setdefault(r["section"], {}).setdefault(r["status"], 0)
        summ[r["section"]][r["status"]] += 1
        tot[r["status"]] = tot.get(r["status"], 0) + 1
    res = dict(source=str(SRC.relative_to(ROOT)), rows=rows, by_section=summ, totals=tot, chandra_rahu=dict(december=crv, record=chandra_rahu_backtest()),
               checks=dict(compared=sum(1 for r in rows if r.get("check")), agree=sum(1 for r in rows if r.get("check", {}).get("agree"))))
    (OUT / "doc_dec2026_coverage_ET.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    print(tot, res["checks"])
    for sec, s_ in summ.items():
        if s_.get("missing") or s_.get("document"):
            print(f"  {sec[:70]:70s} {s_}")
    for r in rows:
        if r.get("check") and not r["check"]["agree"]:
            print("  DIFF", r["section"][:30], r["check"])
    cr = res["chandra_rahu"]["record"]
    print("Chandra Rahu", cr["windows"], {mk: (cr[mk]["all"]["hit_rate"], cr[mk]["all"]["base_rate"], cr[mk]["all"]["p_value"]) for mk in ("spx", "sensex")})


if __name__ == "__main__":
    main()
