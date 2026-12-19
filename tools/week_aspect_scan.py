"""Every aspect active in the COMEX sessions of 14-18 Dec 2026, set against gold and silver session moves.

User, 18 Dec 2026: "Just check for this week alone with all the aspects, so we can narrow down before running
for a big time frame." Narrowing only: five sessions cannot test anything, so every match is compared with how
many features match the other 28 possible up/down patterns of the week.

Degree aspects (0, 30, 45, 60, 90, 120, 135, 150, 180; orb 8 deg with the Moon, 3 deg otherwise) between the
Sun-Pluto and mean nodes, both "in orb for most of the session" and "exact inside the session"; Vedic whole-sign
graha drishti (all 7th; Mars 4/8; Jupiter 5/9; Saturn 3/10; Rahu 7th; Ketu none) and same-sign yuti. Session =
18:00 ET the day before to 17:00 ET; session close = last Yahoo 60m bar ending by 17:00 ET.
Western aspects and outer planets are out of scope as rules; here they are only candidates to score.

Usage: python tools/week_aspect_scan.py [out.json]
"""
import sys, json, datetime as dt, itertools, urllib.request
from zoneinfo import ZoneInfo
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import swisseph as swe
from finastro import ephem as E
E.init()
NY, UTC = ZoneInfo("America/New_York"), dt.timezone.utc
SESS = [dt.date(2026, 12, d) for d in (14, 15, 16, 17, 18)]
B = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu", "Uranus", "Neptune", "Pluto"]
VED = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu"]
DR = {"Sun": (7,), "Mercury": (7,), "Venus": (7,), "Moon": (7,), "Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10), "Rahu": (7,), "Ketu": ()}
ANG = {0: "conjunction", 30: "semi-sextile", 45: "semi-square", 60: "sextile", 90: "square", 120: "trine", 135: "sesquiquadrate", 150: "quincunx", 180: "opposition"}

def lon(t, b):
    j = E.to_jd(t)
    if b in ("Rahu", "Ketu"):
        x = E.calc_ut_checked(j, swe.MEAN_NODE, swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL)[0][0]
        return x if b == "Rahu" else (x + 180) % 360
    return E.longitude(t, b)

def sess_bounds(d):
    return (dt.datetime.combine(d - dt.timedelta(days=1), dt.time(18), NY).astimezone(UTC),
            dt.datetime.combine(d, dt.time(17), NY).astimezone(UTC))

def samples(d):
    a, _ = sess_bounds(d)
    return [a + dt.timedelta(minutes=20 * i + 10) for i in range(69)]

def sep(t, a, b):
    return (lon(t, b) - lon(t, a)) % 360

# ---- prices: session close = last 60m bar ending by 17:00 ET
def bars(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1mo&interval=60m"
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    return [(dt.datetime.fromtimestamp(t, UTC), c) for t, c in zip(r["timestamp"], q["close"]) if c is not None]
moves = {}
now = dt.datetime.now(UTC)
for m, sym in (("gold", "GC=F"), ("silver", "SI=F")):
    bb = bars(sym)
    closes = {}
    for d in [dt.date(2026, 12, 11)] + SESS:
        _, e = sess_bounds(d)
        x = [c for t, c in bb if t < e]
        closes[d] = x[-1]
    prev = closes[dt.date(2026, 12, 11)]
    moves[m] = {}
    for d in SESS:
        moves[m][str(d)] = round(100 * (closes[d] / prev - 1), 2); prev = closes[d]
target = {str(d): (1 if moves["gold"][str(d)] > 0 else 0) for d in SESS}
agree = all((moves["gold"][k] > 0) == (moves["silver"][k] > 0) for k in target)

feats = {}
# A. degree aspects: in orb at session midpoint-majority, and exact moment inside session
for a, b in itertools.combinations(B, 2):
    if {a, b} == {"Rahu", "Ketu"}:
        continue
    orb = 8.0 if "Moon" in (a, b) else 3.0
    for ang, nm in ANG.items():
        on, exact = {}, {}
        for d in SESS:
            pts = samples(d)
            def dev(t):
                s = sep(t, a, b); x = min(abs(s - ang), abs(s - (360 - ang)))
                return x
            on[str(d)] = int(sum(dev(t) <= orb for t in pts) >= 35)
            # exact inside session: sign change of signed deviation for either side
            ex = []
            for tgt in {ang, (360 - ang) % 360}:
                f = lambda t: ((sep(t, a, b) - tgt + 180) % 360) - 180
                prev_t, prev_v = pts[0] - dt.timedelta(minutes=10), None
                grid = [sess_bounds(d)[0] + dt.timedelta(minutes=20 * i) for i in range(70)]
                for t0, t1 in zip(grid, grid[1:]):
                    v0, v1 = f(t0), f(t1)
                    if v0 == 0 or (v0 < 0) != (v1 < 0) and abs(v0 - v1) < 90:
                        lo, hi = t0, t1
                        for _ in range(40):
                            mid = lo + (hi - lo) / 2
                            if (f(lo) < 0) != (f(mid) < 0): hi = mid
                            else: lo = mid
                        ex.append(lo.astimezone(NY).strftime("%a %d %b %H:%M:%S ET"))
            exact[str(d)] = sorted(set(ex))
        if any(on.values()) or any(exact.values()):
            feats[f"{a}-{b} {nm} (orb {orb:g})"] = dict(kind="degree", on=on)
            if any(exact.values()):
                feats[f"{a}-{b} {nm} exact in session"] = dict(kind="degree-exact", on={k: int(bool(v)) for k, v in exact.items()}, times=exact)
# B. Vedic whole-sign graha drishti (incl. same-sign conjunction), session majority
def sign(t, b): return int(lon(t, b) // 30)
for a in VED:
    for b in VED:
        if a == b: continue
        on = {}
        for d in SESS:
            pts = samples(d)
            cnt = 0
            for t in pts:
                h = (sign(t, b) - sign(t, a)) % 12 + 1
                cnt += (h in DR[a])
            on[str(d)] = int(cnt >= 35)
        if any(on.values()):
            feats[f"{a} drishti on {b} (whole sign)"] = dict(kind="drishti", on=on)
    for b in VED:
        if a < b:
            on = {str(d): int(sum(sign(t, a) == sign(t, b) for t in samples(d)) >= 35) for d in SESS}
            if any(on.values()): feats[f"{a}+{b} same sign (yuti)"] = dict(kind="yuti", on=on)

keys = [str(d) for d in SESS]
pat = lambda on: "".join(str(on[k]) for k in keys)
tp = pat(target)
def matches(p, tgt): 
    inv = "".join("1" if c == "0" else "0" for c in tgt)
    return p == tgt or p == inv
nonconst = {k: v for k, v in feats.items() if pat(v["on"]) not in ("00000", "11111")}
hits = [k for k, v in nonconst.items() if matches(pat(v["on"]), tp)]
near = [k for k, v in nonconst.items() if not matches(pat(v["on"]), tp) and
        (sum(x != y for x, y in zip(pat(v["on"]), tp)) == 1 or sum(x == y for x, y in zip(pat(v["on"]), tp)) == 1)]
# null: how many features match each of the other non-constant patterns (polarity pairs)
others = []
for n in range(1, 31):
    p = format(n, "05b")
    if p in (tp, "".join("1" if c == "0" else "0" for c in tp)): continue
    others.append(sum(matches(pat(v["on"]), p) for v in nonconst.values()))
out = dict(made=dt.datetime.now(NY).strftime("%Y-%m-%d %H:%M ET"), sessions=keys, moves=moves, both_metals_same_direction=agree,
           target_pattern_up=tp, features_total=len(feats), features_changing=len(nonconst),
           perfect_matches=[dict(feature=k, pattern=pat(feats[k]["on"]), times=feats[k].get("times")) for k in hits],
           one_off=[dict(feature=k, pattern=pat(feats[k]["on"]), times=feats[k].get("times")) for k in near],
           null_matches_other_patterns=dict(mean=round(sum(others) / len(others), 1), max=max(others), min=min(others), n_patterns=len(others)),
           constant_all_week=sorted(k for k, v in feats.items() if pat(v["on"]) == "11111"),
           all=[dict(feature=k, kind=v["kind"], pattern=pat(v["on"]), times=v.get("times")) for k, v in feats.items()])
HARD = {"conjunction", "square", "opposition", "semi-square", "sesquiquadrate"}
SETS = {"hard": HARD, "soft": {"sextile", "trine"}, "minor": {"semi-sextile", "quincunx"},
        "major": {"conjunction", "sextile", "square", "trine", "opposition"}, "any": set(ANG.values())}
TGT = {"benefics": {"Jupiter", "Venus", "Mercury"}, "malefics": {"Saturn", "Mars", "Rahu", "Ketu", "Sun"},
       "outer planets": {"Uranus", "Neptune", "Pluto"}}
TGT["grahas and nodes"] = TGT["benefics"] | TGT["malefics"]
TGT["all bodies"] = TGT["grahas and nodes"] | TGT["outer planets"]
per = {k: [] for k in keys}
for f in out["all"]:
    if f["kind"] == "degree-exact":
        pair, asp = f["feature"].split(" ")[:2]
        for k in keys:
            per[k] += [(pair.split("-"), asp)] * len(f["times"][k])
groups = {}
for an, A in SETS.items():
    for tn, T in TGT.items():
        groups[f"Moon {an} aspects to {tn}"] = [sum(1 for pr, a in per[k] if "Moon" in pr and a in A and any(b in T for b in pr)) for k in keys]
    groups[f"all {an} aspects"] = [sum(1 for pr, a in per[k] if a in A) for k in keys]
    groups[f"non-Moon {an} aspects"] = [sum(1 for pr, a in per[k] if a in A and "Moon" not in pr) for k in keys]
def separates(c, p):
    up = [c[i] for i in range(5) if p[i] == "1"]; dn = [c[i] for i in range(5) if p[i] == "0"]
    return min(up) > max(dn) or max(up) < min(dn)
inv = "".join("1" if c == "0" else "0" for c in tp)
oth = [sum(separates(c, format(n, "05b")) for c in groups.values()) for n in range(1, 31) if format(n, "05b") not in (tp, inv)]
out["grouped_counts"] = dict(groups=groups, separating=[k for k, c in groups.items() if separates(c, tp)],
                             other_patterns=dict(mean=round(sum(oth) / len(oth), 1), max=max(oth), n_patterns=len(oth)))
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "build/pdfref/week_aspects_2026-12-14_to_18_ET.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("moves", "both_metals_same_direction", "target_pattern_up", "features_total", "features_changing", "null_matches_other_patterns")}, indent=1))
print("PERFECT:"); [print("  ", h["pattern"], h["feature"], h["times"] or "") for h in out["perfect_matches"]]
print("ONE OFF:"); [print("  ", h["pattern"], h["feature"]) for h in out["one_off"]]
print("CONSTANT:", out["constant_all_week"])
print("GROUPED separating:", out["grouped_counts"]["separating"], out["grouped_counts"]["other_patterns"])
