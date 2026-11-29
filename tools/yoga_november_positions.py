"""November 2026: the same yoga worked on one market and failed on the other - the sky on both days (user question, 29 Nov 2026).

    python tools/yoga_november_positions.py

The November yoga calls (tools/yoga_claim.py: yoga at local sunrise, close against the previous close) for the S&P 500 (New
York sunrise) and the BSE Sensex (Mumbai sunrise). For every yoga called on both markets, the planetary positions at each
market's sunrise: sidereal Lahiri sign, degree, nakshatra-pada, retrograde, combust (the project's calibrated thresholds,
finastro.combustion), with the Moon's nakshatra and tithi; then what changed between the success day and the failure day.
Also the market's own trend before the call (5-session change), because a bearish call fails easily in a rising market.
Writes build/pdfref/yoga_november_positions_ET.json.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import pathlib
import sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("yc_np", ROOT / "tools" / "yoga_claim.py")
YC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(YC)
from finastro import combustion, ephem  # noqa: E402

OUT = ROOT / "build" / "pdfref" / "yoga_november_positions_ET.json"
BODIES = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu")
SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
NAKS = ("Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
        "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
        "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati")
TZ = {"spx": ZoneInfo("America/New_York"), "sensex": ZoneInfo("Asia/Kolkata")}


def sky(t):
    sun = ephem.position(t, "Sun").lon
    out = {}
    for b in BODIES:
        p = ephem.position(t, b)
        retro = p.speed < 0 if b not in ("Rahu", "Ketu") else True
        comb = None
        if b in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn"):
            gap = abs((p.lon - sun + 180) % 360 - 180)
            comb = gap <= combustion.threshold(b, retro and b != "Moon")
        n = int(p.lon // (360 / 27))
        out[b] = dict(lon=round(p.lon, 3), sign=SIGNS[int(p.lon // 30)], deg=f"{int(p.lon % 30)}°{int((p.lon % 1) * 60):02d}′",
                      nakshatra=f"{NAKS[n]}-{int((p.lon % (360 / 27)) // (360 / 108)) + 1}", retro=retro, combust=comb, speed=round(p.speed, 3))
    el = (out["Moon"]["lon"] - sun) % 360
    t_ = int(el // 12) + 1
    return out, dict(tithi=t_, paksha="Shukla" if t_ <= 15 else "Krishna", elongation=round(el, 2))


def main():
    ephem.init()
    YC.set_frame()
    calls = {}
    for mk in ("spx", "sensex"):
        rows, _ = YC.read_prices(YC.MK[mk]["file"], mk)
        ds = [r[0] for r in rows]
        days = YC.sessions(mk, rows, dt.date(2026, 11, 1), dt.date(2026, 11, 29))
        for x in days:
            c = YC.call_of(x["ys"])
            if not c:
                continue
            i = ds.index(x["d"])
            trend = (rows[i - 1][2] / rows[i - 6][2] - 1) * 100
            pos, moon = sky(x["sunrise"])
            calls.setdefault(YC.YN[x["ys"]], {})[mk] = dict(date=str(x["d"]), sunrise=x["sunrise"].astimezone(TZ[mk]).strftime("%d %b %H:%M %Z"),
                                                             call=YC.word(c), move=round(x["r1"], 2), result="right" if (x["r1"] > 0) == (c > 0) else "wrong",
                                                             counts=abs(x["r1"]) >= YC.FLAT, trend5=round(trend, 2), positions=pos, moon=moon)
    pairs = []
    for y, v in calls.items():
        if len(v) == 2:
            a, b = v["spx"], v["sensex"]
            diff = {bd: dict(spx=f"{a['positions'][bd]['sign']} {a['positions'][bd]['deg']}", sensex=f"{b['positions'][bd]['sign']} {b['positions'][bd]['deg']}",
                             moved_deg=round((b["positions"][bd]["lon"] - a["positions"][bd]["lon"] + 180) % 360 - 180, 2),
                             sign_changed=a["positions"][bd]["sign"] != b["positions"][bd]["sign"],
                             nakshatra_changed=a["positions"][bd]["nakshatra"].split("-")[0] != b["positions"][bd]["nakshatra"].split("-")[0])
                    for bd in BODIES}
            pairs.append(dict(yoga=y, split=a["result"] != b["result"], spx=a, sensex=b, difference=diff))
    OUT.write_text(json.dumps(dict(pairs=pairs), indent=1, default=str))
    for p in pairs:
        a, b = p["spx"], p["sensex"]
        print(f"\n== {p['yoga']} ({a['call']}) {'SPLIT' if p['split'] else 'same result'}")
        for mk, c in (("S&P", a), ("Sensex", b)):
            print(f"  {mk:<6} {c['date']} sunrise {c['sunrise']}: move {c['move']:+.2f}% -> {c['result']}{'' if c['counts'] else ' (under 0.5%)'}; "
                  f"prior 5 sessions {c['trend5']:+.2f}%; Moon {c['positions']['Moon']['nakshatra']}, tithi {c['moon']['tithi']} {c['moon']['paksha']}")
        for bd, d in p["difference"].items():
            flag = (" SIGN CHANGE" if d["sign_changed"] else "") + (" nakshatra change" if d["nakshatra_changed"] else "")
            ra, rb = a["positions"][bd], b["positions"][bd]
            extra = ("R" if ra["retro"] and bd not in ("Rahu", "Ketu") else "") + (" comb" if ra["combust"] else "")
            print(f"    {bd:<8} {d['spx']:<20} {d['sensex']:<20} moved {d['moved_deg']:+7.2f}° {extra}{flag}")
    print(f"\nwrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
