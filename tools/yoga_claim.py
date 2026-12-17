"""FinAstrology11 yoga claim (an X post, 28 Nov 2026): eight nithya yogas as day calls, checked on the S&P 500 (NYSE) and
the BSE Sensex.

    python tools/yoga_claim.py

The post (@FinAstrology11, "Financial Astrology", 28 Nov 2026, "for learning and backtesting purpose", #Nifty50):
  bullish yogas  Shiva, Saubhagya, Priti
  bearish yogas  Shukla, Siddhi, Dhriti, Atiganda, Vyaghata
  "Accuracy - 65 to 74%"
It names no source and no test period, so it is an outside forecast: checked and scored, never added to our rules. The post
is about the Nifty 50; the Sensex stands in for it (the project's Indian market) and the S&P 500 for the NYSE.

Yoga: (sidereal Sun + Moon) / 13 deg 20' (Lahiri; finastro.ephem.sum_angle), the panchang's nithya yoga. Shukla (24th) is
not Shula (9th). A day's yoga is the one in force at local sunrise, the panchang convention and the one our TA/KD yoga
rules use: Mumbai for the Sensex, New York for the S&P (finastro.panchang.sunrise: disc centre, no refraction). Checks
with other readings: the yoga at the open (09:15 IST, 09:30 ET), the yoga in force for most of the session (to 15:30 IST,
16:00 ET), and for the S&P the Indian almanac's yoga (Mumbai sunrise of the same date).
A bullish yoga calls that session up and a bearish one down (close against the previous close); other yogas make no call.
Scored two ways: every call (up or down as called; how the post's "accuracy" reads), and the project's rule
(PROJECT_KNOWLEDGE section 6), where moves under 0.5% are too small to count. Chance = the share of sessions that went the
call's way in the same Nov-Nov year (for November 2026 and the forward record: in that period), so a bullish call in a
rising year is not credited with the trend; two-sided p (exact up to 600 calls).
November 2026: every session 2-27 Nov (the Sensex's 27 Nov close is the Yahoo quote close, as in november_review.py).
The post came on 28 Nov, so the forward record starts on 30 Nov; its calls are listed to 31 Dec 2027 and scored as
prices arrive.
Long records: 20 Nov 2000 - 31 Oct 2026 on both markets (halves split at 20 Nov 2013) and the S&P 20 Nov 1928 - 19 Nov
2000. Also: each yoga alone (Benjamini-Hochberg over the 16 yoga-market tests); the claimed list's rank among 20,000
random lists of 3 bullish and 5 bearish yogas; the months and 12-month stretches at 65% or more; the last 12 months
against the 25 years before; and what fitting the best 3+5 list on one year and trading it the next would have given.
What-if, November 2026: every day-call method the calendar scores (forward_daybyday's layers, pooled as the November
review pools them, from the November day data) with the claim added as one more method, as one more vote in a single
call a day, and as a combined-model layer fitted like the others (combined_probability.fit: shrunk state rates, log
likelihood ratios, walk-forward Brier for 'kept'). The claim stays outside the rules.
Writes build/pdfref/yoga_claim_ET.json (shown in the 2026 calendar).
"""
from __future__ import annotations

import collections
import csv
import datetime as dt
import gzip
import importlib.util
import json
import math
import pathlib
import random
import statistics
import sys
from zoneinfo import ZoneInfo

import swisseph as swe
import sys as _sys
import pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parents[1]))
from finastro.ephem import calc_ut_auto  # noqa: E402  checked pinned files; explicit Moshier only before 1800

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "pdfref"
sys.path.insert(0, str(ROOT))
from finastro import ephem, panchang  # noqa: E402
from finastro.config import CONF  # noqa: E402

ET, IST, UTC = ZoneInfo("America/New_York"), ZoneInfo("Asia/Kolkata"), dt.timezone.utc
YN = panchang.YOGA_NAMES
ARC = 360 / 27
CLAIM = dict(source="FinAstrology11", handle="@FinAstrology11", where="X", posted="2026-11-28", market="Nifty 50",
             note="For learning and backtesting purpose.", bullish=["Shiva", "Saubhagya", "Priti"],
             bearish=["Shukla", "Siddhi", "Dhriti", "Atiganda", "Vyaghata"], accuracy="65 to 74%")
BULL = frozenset(YN.index(n) for n in CLAIM["bullish"])         # 0-based yoga numbers, as finastro.ephem.sum_angle // ARC
BEAR = frozenset(YN.index(n) for n in CLAIM["bearish"])
MK = {"spx": dict(name="S&P 500", short="S&P", file="spx_GSPC_daily_2000.csv", tz=ET, tzname="ET", loc="new_york", city="New York",
                  open=dt.time(9, 30), close=dt.time(16, 0)),
      "sensex": dict(name="BSE Sensex", short="Sensex", file="sensex_BSESN_daily_2000.csv", tz=IST, tzname="IST", loc="mumbai", city="Mumbai",
                     open=dt.time(9, 15), close=dt.time(15, 30))}
OLD_FILE = "spx_GSPC_daily_1928.csv"
LO, HI, SPLIT = dt.date(2000, 11, 20), dt.date(2026, 10, 31), dt.date(2013, 11, 20)
OLD_LO, OLD_HI = dt.date(1928, 11, 20), dt.date(2000, 11, 19)
RECENT = (dt.date(2025, 11, 1), dt.date(2026, 10, 31))
NOV = (dt.date(2026, 11, 1), dt.date(2026, 11, 30))
FWD, FWD_TO = dt.date(2026, 11, 30), dt.date(2027, 12, 31)      # forward record: scored to FWD_TO as prices arrive
LIST_TO = dt.date(2027, 1, 31)                                   # calls listed day by day to here (or the last price, if later)
OVERRIDE = {("sensex", dt.date(2026, 11, 27)): 83339.26}        # Yahoo quote close; the daily bar's close was empty (as november_review.py)
FLAT = 0.5
SEED = 20261128
DRAWS = 20000
KEYS = {"ys": "yoga at sunrise", "yo": "yoga at the open", "ym": "yoga for most of the session", "yi": "Indian almanac's yoga (Mumbai sunrise)"}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ yogas
def set_frame():
    """The configured ayanamsha (Lahiri), set explicitly: Swiss Ephemeris keeps the sidereal mode as global state that
    other code can change after finastro.ephem.init() has run once."""
    ephem.init()
    swe.set_sid_mode(ephem.SIDM[CONF["ayanamsha"]])


def yoga(t):
    """0-based nithya yoga in force at instant t."""
    return int(ephem.sum_angle(t) // ARC)


def call_of(y, bull=BULL, bear=BEAR):
    return 1 if y in bull else -1 if y in bear else 0


def word(c):
    return "Bullish" if c > 0 else "Bearish" if c < 0 else "no call"


def session_yogas(mk, d):
    """Sunrise instant and the yoga by each reading for market mk's session on date d."""
    cfg = MK[mk]
    sr = panchang.sunrise(d, CONF["locations"][cfg["loc"]])
    to, tc = dt.datetime.combine(d, cfg["open"], cfg["tz"]), dt.datetime.combine(d, cfg["close"], cfg["tz"])
    ao, ac = ephem.sum_angle(to), ephem.sum_angle(tc)
    yo, yc = int(ao // ARC), int(ac // ARC)
    # a yoga lasts 19.5 h or more, so a session holds at most one change; the yoga before it rules if it covers half the session
    ym = yo if yo == yc or ((yo + 1) * ARC - ao) % 360 >= ((ac - ao) % 360) / 2 else yc
    x = dict(sunrise=sr, ys=yoga(sr), yo=yo, ym=ym)
    if mk == "spx":
        x["yi"] = yoga(panchang.sunrise(d, CONF["locations"]["mumbai"]))
    return x


def yoga_span(t):
    """(start, end) instants of the yoga in force at t."""
    a = ephem.yoga_ingresses(t - dt.timedelta(hours=30), t)
    b = ephem.yoga_ingresses(t, t + dt.timedelta(hours=30))
    return (a[-1][0] if a else None), (b[0][0] if b else None)


def direct_sunrise_yoga(mk, d):
    """The sunrise yoga recomputed with Swiss Ephemeris directly (no finastro wrappers), for the self-check."""
    loc = CONF["locations"][MK[mk]["loc"]]
    u = dt.datetime(d.year, d.month, d.day, tzinfo=MK[mk]["tz"]).astimezone(UTC)
    j0 = swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60)
    j = swe.rise_trans(j0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER | swe.BIT_NO_REFRACTION, (loc["lon"], loc["lat"], 0), 0, 0, swe.FLG_SWIEPH)[1][0]
    set_frame()
    f = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
    return int(((calc_ut_auto(j, swe.MOON, f)[0][0] + calc_ut_auto(j, swe.SUN, f)[0][0]) % 360) // ARC)


# ------------------------------------------------------------------ prices and sessions
def read_prices(fname, mk=None):
    rows = [(dt.date.fromisoformat(r["date"]), float(r["open"]) if r["open"] else None, float(r["close"]))
            for r in csv.DictReader(open(OUT / "backtest" / fname)) if r["close"]]
    have, marked = {r[0] for r in rows}, []
    for (m, d), v in OVERRIDE.items():
        if m == mk and d not in have and d > max(have):
            rows.append((d, None, v))
            marked.append(f"{MK[m]['short']} {d.day} {d:%b %Y}: {v:,.2f} (Yahoo quote close; the daily bar had none)")
    return sorted(rows), marked


def sessions(mk, rows, a, b, full=True):
    """Sessions in [a, b]: date, the yogas, r1 (close vs previous close, %) and oc (open to close, %)."""
    out = []
    for i in range(1, len(rows)):
        d, o, c = rows[i]
        if not (a <= d <= b):
            continue
        pc = rows[i - 1][2]
        x = dict(d=d, r1=(c / pc - 1) * 100, oc=(c / o - 1) * 100 if o else None, close=c, prev=pc)
        if full:
            x.update(session_yogas(mk, d))
        else:
            x["ys"] = yoga(panchang.sunrise(d, CONF["locations"]["new_york"]))
        out.append(x)
    return out


def nov_year(d):
    return d.year if d >= dt.date(d.year, 11, 20) else d.year - 1


def up_shares(days, field="r1", period=nov_year):
    """Per period: the up share among nonzero moves (every call) and among moves of 0.5% or more (the rule)."""
    s = collections.defaultdict(lambda: [0, 0, 0, 0])
    for x in days:
        v = x[field]
        if v is None:
            continue
        k = period(x["d"])
        if v != 0:
            s[k][0] += v > 0
            s[k][1] += 1
        if abs(v) >= FLAT:
            s[k][2] += v > 0
            s[k][3] += 1
    return {k: (a / b if b else 0.5, c / e if e else 0.5) for k, (a, b, c, e) in s.items()}


# ------------------------------------------------------------------ statistics
def pb_dist(probs):
    dist = [1.0]
    for q in probs:
        new = [0.0] * (len(dist) + 1)
        for i, v in enumerate(dist):
            new[i] += v * (1 - q)
            new[i + 1] += v * q
        dist = new
    return dist


def p_two(k, probs):
    """Two-sided p of k successes when trial i succeeds with probability probs[i] (exact up to 600 trials, else normal)."""
    n = len(probs)
    if not n:
        return None
    if n <= 600:
        dist = pb_dist(probs)
        return round(min(1.0, sum(v for v in dist if v <= dist[k] * (1 + 1e-9))), 4)
    mu, var = sum(probs), sum(q * (1 - q) for q in probs)
    return round(math.erfc(abs(k - mu) / math.sqrt(var) / math.sqrt(2)), 4) if var else None


def bh(ps):
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    q, prev = [1.0] * m, 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, ps[i] * m / rank)
        q[i] = round(prev, 4)
    return q


def judge(items, which):
    """items: (call, move, (P(up) among nonzero moves, P(up) among 0.5%+ moves)).
    which: 'all' = every call (a move of exactly 0 is skipped), 'rule' = moves of 0.5% or more."""
    j = 0 if which == "all" else 1
    its = [(c, r, u[j]) for c, r, u in items if c and r is not None and (r != 0 if j == 0 else abs(r) >= FLAT)]
    n = len(its)
    if not n:
        return dict(n=0, right=0, hit=None, chance=None, edge=None, p=None, up_calls=0, down_calls=0)
    right = sum((r > 0) == (c > 0) for c, r, _ in its)
    probs = [u if c > 0 else 1 - u for c, _, u in its]
    exp = sum(probs)
    return dict(n=n, right=right, hit=round(right / n * 100, 1), chance=round(exp / n * 100, 1), edge=round((right - exp) / n * 100, 1),
                p=p_two(right, probs), up_calls=sum(c > 0 for c, *_ in its), down_calls=sum(c < 0 for c, *_ in its))


def score(days, key, shares, bull=BULL, bear=BEAR, a=None, b=None, field="r1", period=nov_year):
    items = [(call_of(x[key], bull, bear), x[field], shares[period(x["d"])]) for x in days
             if (a is None or x["d"] >= a) and (b is None or x["d"] <= b) and x[field] is not None]
    return dict(all=judge(items, "all"), rule=judge(items, "rule"))


def tallies(days, shares, a=None, b=None, key="ys"):
    """Per yoga: [ups, decided, expected ups, variance] under the rule, and [ups, moves] for every call."""
    t = {y: [0, 0, 0.0, 0.0, 0, 0] for y in range(27)}
    for x in days:
        if (a and x["d"] < a) or (b and x["d"] > b):
            continue
        s = t[x[key]]
        if x["r1"] != 0:
            s[4] += x["r1"] > 0
            s[5] += 1
        if abs(x["r1"]) >= FLAT:
            q = shares[nov_year(x["d"])][1]
            s[0] += x["r1"] > 0
            s[1] += 1
            s[2] += q
            s[3] += q * (1 - q)
    return t


def set_rule(t, bull, bear):
    """(right, decided, expected right, variance) of a bullish/bearish yoga list under the rule, from tallies."""
    k = sum(t[y][0] for y in bull) + sum(t[y][1] - t[y][0] for y in bear)
    n = sum(t[y][1] for y in bull) + sum(t[y][1] for y in bear)
    mu = sum(t[y][2] for y in bull) + sum(t[y][1] - t[y][2] for y in bear)
    var = sum(t[y][3] for y in list(bull) + list(bear))
    return k, n, mu, var


def set_all(t, bull, bear):
    """(right, calls) of a list counting every call, from tallies."""
    k = sum(t[y][4] for y in bull) + sum(t[y][5] - t[y][4] for y in bear)
    return k, sum(t[y][5] for y in list(bull) + list(bear))


def best_list(t, rule=True):
    """The 3 yogas that rose most often and the 5 that fell most often (an after-the-fact pick)."""
    if rule:
        order = sorted(range(27), key=lambda y: ((t[y][0] - t[y][2]) / t[y][1]) if t[y][1] else 0)
    else:
        order = sorted(range(27), key=lambda y: (t[y][4] / t[y][5]) if t[y][5] else 0.5)
    return frozenset(order[-3:]), frozenset(order[:5])


def names(ys):
    return [YN[y] for y in sorted(ys)]


# ------------------------------------------------------------------ the long records
def long_record(mk, days, rng):
    sh, sh_oc = up_shares(days), up_shares(days, "oc")
    rec = dict(window=f"{days[0]['d']} to {days[-1]['d']}", sessions=len(days))
    rec["main"] = score(days, "ys", sh)
    rec["halves"] = {f"{LO.year}-{SPLIT.year}": score(days, "ys", sh, b=SPLIT - dt.timedelta(days=1)),
                     f"{SPLIT.year}-{HI.year}": score(days, "ys", sh, a=SPLIT)}
    rec["readings"] = {KEYS[k]: score(days, k, sh) for k in ("yo", "ym", "yi") if k in days[0]}
    if mk == "sensex":                      # the S&P file's opens equal the previous close on about 2,000 early sessions; not used
        rec["session_only"] = score(days, "ys", sh_oc, field="oc")
    rec["bullish_list"] = score(days, "ys", sh, bear=frozenset())
    rec["bearish_list"] = score(days, "ys", sh, bull=frozenset())
    rec["mean_move"] = {w: round(statistics.mean(x["r1"] for x in days if call_of(x["ys"]) == c), 3) for w, c in (("bullish", 1), ("bearish", -1), ("no call", 0))}
    # each yoga alone
    ys = []
    for y in sorted(BULL | BEAR, key=lambda v: (v not in BULL, v)):
        c = call_of(y)
        items = [(c, x["r1"], sh[nov_year(x["d"])]) for x in days if x["ys"] == y]
        ys.append(dict(yoga=YN[y], call=word(c), all=judge(items, "all"), rule=judge(items, "rule"),
                       mean=round(statistics.mean(r for _, r, _ in items), 3), days=len(items)))
    rec["yogas"] = ys
    # months at 65% (every call) against what chance gives for the same calls
    by = collections.defaultdict(list)
    for x in days:
        c = call_of(x["ys"])
        if c and x["r1"] != 0:
            u = sh[nov_year(x["d"])][0]
            by[(x["d"].year, x["d"].month)].append(((x["r1"] > 0) == (c > 0), u if c > 0 else 1 - u))
    at = exp = 0.0
    for its in by.values():
        need = math.ceil(0.65 * len(its) - 1e-9)
        at += sum(a for a, _ in its) >= need
        exp += sum(pb_dist([q for _, q in its])[need:])
    rec["months"] = dict(months=len(by), median_calls=statistics.median(len(v) for v in by.values()), at65=int(at),
                         at65_pct=round(at / len(by) * 100), chance_pct=round(exp / len(by) * 100))
    # calendar years (every call)
    yrs = collections.defaultdict(lambda: [0, 0])
    for x in days:
        c = call_of(x["ys"])
        if c and x["r1"] != 0:
            yrs[x["d"].year][0] += (x["r1"] > 0) == (c > 0)
            yrs[x["d"].year][1] += 1
    rec["years"] = [dict(year=y, right=k, n=n, hit=round(k / n * 100, 1)) for y, (k, n) in sorted(yrs.items())]
    # rolling 12 months (every call): best, worst, and how often chance alone gives a best stretch that high
    cs = [(x["d"], (x["r1"] > 0) == (call_of(x["ys"]) > 0), (lambda u, c: u if c > 0 else 1 - u)(sh[nov_year(x["d"])][0], call_of(x["ys"])))
          for x in days if call_of(x["ys"]) and x["r1"] != 0]
    ds = [c[0] for c in cs]
    starts, j = [], 0
    for i in range(len(ds)):
        while ds[j] < ds[i] - dt.timedelta(days=365):
            j += 1
        starts.append(j)
    valid = [i for i in range(len(ds)) if ds[i] - ds[0] >= dt.timedelta(days=365)]

    def stretches(oks):
        pref = [0]
        for o in oks:
            pref.append(pref[-1] + o)
        return [((pref[i + 1] - pref[starts[i]]) / (i - starts[i] + 1), i) for i in valid]

    st = stretches([c[1] for c in cs])
    hi_, lo_ = max(st), min(st)
    sims = [max(stretches([rng.random() < c[2] for c in cs]))[0] for _ in range(2000)]
    rec["rolling12"] = dict(best=round(hi_[0] * 100, 1), best_end=str(ds[hi_[1]]), best_calls=hi_[1] - starts[hi_[1]] + 1,
                            worst=round(lo_[0] * 100, 1), worst_end=str(ds[lo_[1]]), windows=len(st), at65=sum(h >= 0.65 for h, _ in st),
                            chance_best_median=round(statistics.median(sims) * 100, 1),
                            chance_reach_pct=round(sum(s >= hi_[0] for s in sims) / len(sims) * 100, 1))
    # the claimed list among random 3+5 lists (rule, edge over chance in points)
    t = tallies(days, sh)
    k, n, mu, var = set_rule(t, BULL, BEAR)
    claim = (k - mu) / n * 100
    edges = []
    for _ in range(DRAWS):
        pick = rng.sample(range(27), 8)
        k2, n2, mu2, _ = set_rule(t, pick[:3], pick[3:])
        edges.append((k2 - mu2) / n2 * 100)
    edges.sort()
    rec["random_lists"] = dict(draws=DRAWS, claim_edge=round(claim, 1), as_good_pct=round(sum(e >= claim for e in edges) / DRAWS * 100, 1),
                               range95=[round(edges[int(DRAWS * 0.025)], 1), round(edges[int(DRAWS * 0.975)], 1)])
    # the ceiling: the best list picked on the whole record, in sample
    cb, cr = best_list(t)
    k, n, mu, _ = set_rule(t, cb, cr)
    rec["ceiling"] = dict(bullish=names(cb), bearish=names(cr), right=k, n=n, hit=round(k / n * 100, 1), chance=round(mu / n * 100, 1))
    # walk-forward: the best list picked on 2000-2013, scored on 2013-2026
    ta, tb = tallies(days, sh, b=SPLIT - dt.timedelta(days=1)), tallies(days, sh, a=SPLIT)
    wb, wr = best_list(ta)
    k1, n1, mu1, _ = set_rule(ta, wb, wr)
    k2, n2, mu2, v2 = set_rule(tb, wb, wr)
    rec["walk_forward"] = dict(bullish=names(wb), bearish=names(wr), fitted=dict(hit=round(k1 / n1 * 100, 1), chance=round(mu1 / n1 * 100, 1), n=n1),
                               after=dict(right=k2, n=n2, hit=round(k2 / n2 * 100, 1), chance=round(mu2 / n2 * 100, 1),
                                          p=round(math.erfc(abs(k2 - mu2) / math.sqrt(v2) / math.sqrt(2)), 4)))
    # the last 12 months against the 25 years before, and the claimed list's rank among random lists in those 12 months
    rec["recent"] = dict(window=f"{RECENT[0]} to {RECENT[1]}", last12=score(days, "ys", sh, a=RECENT[0], b=RECENT[1]),
                         before=score(days, "ys", sh, b=RECENT[0] - dt.timedelta(days=1)),
                         readings={KEYS[k]: score(days, k, sh, a=RECENT[0], b=RECENT[1]) for k in ("yo", "ym", "yi") if k in days[0]})
    tr = tallies(days, sh, RECENT[0], RECENT[1])
    k, n = set_all(tr, BULL, BEAR)
    accs = []
    for _ in range(DRAWS):
        pick = rng.sample(range(27), 8)
        k2, n2 = set_all(tr, pick[:3], pick[3:])
        accs.append(k2 / n2)
    bb, br = best_list(tr, rule=False)
    kb, nb = set_all(tr, bb, br)
    rec["recent"].update(as_good_pct=round(sum(a >= k / n for a in accs) / DRAWS * 100, 2), at65_pct=round(sum(a >= 0.65 for a in accs) / DRAWS * 100, 1),
                         best=dict(bullish=names(bb), bearish=names(br), right=kb, n=nb, hit=round(kb / nb * 100, 1)),
                         by_yoga=[dict(yoga=YN[y], call=word(call_of(y)), up=tr[y][4], n=tr[y][5]) for y in sorted(BULL | BEAR, key=lambda v: (v not in BULL, v))])
    # fit the best list on one Nov-Oct year, trade it the next (every call), 25 times
    fits = []
    for y in range(LO.year + 1, HI.year):
        a1, b1, a2, b2 = dt.date(y - 1, 11, 1), dt.date(y, 10, 31), dt.date(y, 11, 1), dt.date(y + 1, 10, 31)
        if a1 < LO - dt.timedelta(days=30):
            continue
        t1, t2 = tallies(days, sh, a1, b1), tallies(days, sh, a2, b2)
        fb, fr = best_list(t1, rule=False)
        k1, n1 = set_all(t1, fb, fr)
        k2, n2 = set_all(t2, fb, fr)
        fits.append(dict(fit=f"{a1:%b %Y}-{b1:%b %Y}", fitted=round(k1 / n1 * 100, 1), next=round(k2 / n2 * 100, 1), right=k2, n=n2))
    rec["fit_next"] = dict(fits=fits, fitted_median=statistics.median(f["fitted"] for f in fits), fitted_range=[min(f["fitted"] for f in fits), max(f["fitted"] for f in fits)],
                           next_median=statistics.median(f["next"] for f in fits), next_range=[min(f["next"] for f in fits), max(f["next"] for f in fits)],
                           next_pooled=round(sum(f["right"] for f in fits) / sum(f["n"] for f in fits) * 100, 1), next_at65=sum(f["next"] >= 65 for f in fits))
    return rec


# ------------------------------------------------------------------ November 2026 and the forward record
def fmt_t(t, tz):
    return f"{t.astimezone(tz):%d %b %H:%M}" if t else "–"


def day_row(mk, d, x=None):
    """One market's call for date d: the yogas, the sunrise yoga's span, the call and, with x (a session), the result."""
    y = x if x and "ys" in x else session_yogas(mk, d)
    tz, tn = MK[mk]["tz"], MK[mk]["tzname"]
    s, e = yoga_span(y["sunrise"])
    c = call_of(y["ys"])
    row = dict(yoga=YN[y["ys"]], sunrise=f"{y['sunrise'].astimezone(tz):%H:%M} {tn}", call=word(c),
               span=f"{fmt_t(s, tz)} – {fmt_t(e, tz)} {tn}", span_et=f"{fmt_t(s, ET)} – {fmt_t(e, ET)} ET",
               ends_et=e.astimezone(ET).isoformat() if e else None,
               open=dict(yoga=YN[y["yo"]], call=word(call_of(y["yo"]))), most=dict(yoga=YN[y["ym"]], call=word(call_of(y["ym"]))))
    if "yi" in y:
        row["india"] = dict(yoga=YN[y["yi"]], call=word(call_of(y["yi"])))
    if x:
        r = x["r1"]
        row.update(move=round(r, 2), close=round(x["close"], 2))
        row["result"] = "–" if not c or r == 0 else ("right" if (r > 0) == (c > 0) else "wrong")
        row["result_rule"] = "–" if not c else ("too small" if abs(r) < FLAT else row["result"])
    return row


def month_block(ss):
    sh = up_shares(ss, period=lambda d: "p")
    out = dict(score={KEYS[k]: score(ss, k, sh, period=lambda d: "p") for k in ("ys", "yo", "ym", "yi") if ss and k in ss[0]},
               up_share=dict(all=round(sh["p"][0] * 100, 1), rule=round(sh["p"][1] * 100, 1)) if ss else None)
    out["main"] = out["score"].get(KEYS["ys"]) if ss else None
    return out


# ------------------------------------------------------------------ what-if: every method plus the yoga claim, November 2026
DAYS_NOV = OUT / "backtest" / "days_2026-11-01_to_2026-11-30.json.gz"    # November day data (tools/week_deep_dive.py nov), as november_review.py reads it
SHRINK = 200                                                               # as combined_probability.py: pseudo-days pulling a state's rate to the base
FIT_FROM, WF_SPLIT = dt.date(2000, 1, 1), dt.date(2013, 1, 1)             # the combined model's history start and walk-forward split


def _logit(p):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def _sig(z):
    return 1 / (1 + math.exp(-z))


def sunrise_states(mk, rows, a, b):
    """(date, r1, the claim's call from the yoga at local sunrise) for every session in [a, b]."""
    loc = CONF["locations"][MK[mk]["loc"]]
    return [(rows[i][0], (rows[i][2] / rows[i - 1][2] - 1) * 100, call_of(yoga(panchang.sunrise(rows[i][0], loc))))
            for i in range(1, len(rows)) if a <= rows[i][0] <= b]


def fit_layer(st):
    """The claim as a combined-model layer, fitted as combined_probability.fit does: per state (bullish, bearish, no call)
    the share of up sessions, shrunk toward the base rate; its log likelihood ratio is what the layer adds to the log-odds."""
    base = sum(r > 0 for _, r, _ in st) / len(st)
    cnt = {s: [0, 0] for s in (1, -1, 0)}
    for _, r, s in st:
        cnt[s][0] += 1
        cnt[s][1] += r > 0
    llr = {s: _logit((k + SHRINK * base) / (n + SHRINK)) - _logit(base) for s, (n, k) in cnt.items()}
    return base, cnt, llr


def all_methods(prices, nov):
    """November 2026 scored with every method the calendar uses for day calls (forward_daybyday's layers, pooled as the
    November review pools them), then with the yoga claim added three ways: as one more method in the pool, as one more
    vote in a single combined call a day, and as a layer of the combined model fitted like its others. A what-if: the
    claim stays outside the rules."""
    if not DAYS_NOV.exists():
        return dict(missing=f"{DAYS_NOV.name} is not built (python tools/week_deep_dive.py nov)")
    NR = load(ROOT / "tools" / "november_review.py", "nr_yoga")
    AF = load(ROOT / "tools" / "author_forecasts.py", "af_yoga")
    fdays = {d: v for f in AF.FORECASTS if f["kind"] == "days" for d, v in f["days"].items()}
    days = json.load(gzip.open(DAYS_NOV, "rt", encoding="utf-8"))["days"]
    review = json.loads((OUT / "november_review_2026-11_ET.json").read_text()) if (OUT / "november_review_2026-11_ET.json").exists() else {}
    last = dt.date.fromisoformat(review.get("last", "2026-11-27"))
    ycall = {r["date"]: {mk: {"Bullish": 1, "Bearish": -1}.get((r.get(mk) or {}).get("call"), 0) for mk in MK} for r in nov["days"]}
    # the calendar's day-call methods as forward_daybyday.score pools them: its layers less the every-day lean, which is not a call
    methods = {m for m in NR.FD_LAYERS if not m.startswith("Combined lean")}
    res, both = dict(layers=sorted(methods), last=str(last), markets={}), collections.defaultdict(list)
    for mk in MK:
        rows = prices[mk]
        r1 = {rows[i][0]: (rows[i][2] / rows[i - 1][2] - 1) * 100 for i in range(1, len(rows))}
        ss = [dict(d=d, r1=v) for d, v in r1.items() if NOV[0] <= d <= last]
        u = up_shares(ss, period=lambda d: "p")["p"]
        # the yoga layer for the model, fitted on the model's history before November; kept only if it helps out of sample
        st = sunrise_states(mk, rows, FIT_FROM, NOV[0] - dt.timedelta(days=1))
        base, cnt, llr = fit_layer(st)
        b0, _, w0 = fit_layer([s for s in st if s[0] < WF_SPLIT])
        test = [s for s in st if s[0] >= WF_SPLIT]
        brier0 = statistics.mean((b0 - (r > 0)) ** 2 for _, r, _ in test)
        brier1 = statistics.mean((_sig(_logit(b0) + w0[s]) - (r > 0)) ** 2 for _, r, s in test)
        it = collections.defaultdict(list)
        changed = dict(vote=[], model=[])
        for x in days:
            d = dt.date.fromisoformat(x["date"])
            pr = x["prob"].get(mk)
            if not pr or d > last or d not in r1:
                continue
            r, y = r1[d], ycall.get(x["date"], {}).get(mk, 0)
            calls = [c1 for layer, c1, _ in NR.layer_calls(x, mk, pr, fdays) if layer in methods and c1]
            it["pool"] += [(c, r, u) for c in calls]
            it["pool_y"] += [(c, r, u) for c in calls + ([y] if y else [])]
            v0, v1 = NR.sgn(sum(calls)), NR.sgn(sum(calls) + y)
            it["vote"] += [(v0, r, u)] if v0 else []
            it["vote_y"] += [(v1, r, u)] if v1 else []
            if v0 != v1:
                changed["vote"].append(dict(date=x["date"], net=sum(calls), methods=len(calls), yoga=word(y), move=round(r, 2),
                                              before=word(v0), after=word(v1)))
            p0, b = pr["all"]["up1"], pr["base"]["up1"]
            p1 = _sig(_logit(p0 / 100) + llr[y]) * 100
            m0, m1 = NR.band(p0, b), NR.band(p1, b)
            it["model"] += [(m0, r, u)] if m0 else []
            it["model_y"] += [(m1, r, u)] if m1 else []
            if m0 != m1:
                changed["model"].append(dict(date=x["date"], p=round(p0, 1), p_yoga=round(p1, 1), base=b, yoga=word(y), move=round(r, 2),
                                               before=word(m0), after=word(m1)))
        for k, v in it.items():
            both[k] += v
        sc = {k: dict(all=judge(v, "all"), rule=judge(v, "rule")) for k, v in it.items()}
        fp = review.get("fd_pooled", {}).get(mk, {})
        res["markets"][mk] = dict(
            up_share=dict(all=round(u[0] * 100, 1), rule=round(u[1] * 100, 1)),
            pooled=dict(without=sc["pool"], with_yoga=sc["pool_y"]), vote=dict(without=sc["vote"], with_yoga=sc["vote_y"], changed=changed["vote"]),
            model=dict(without=sc["model"], with_yoga=sc["model_y"], changed=changed["model"],
                       layer=dict(fitted=f"{st[0][0]} to {st[-1][0]}", base=round(base * 100, 1),
                                  states={word(s): dict(sessions=n, up=round(k / n * 100, 1), llr=round(llr[s], 4),
                                                        shift=round((_sig(_logit(base) + llr[s]) - base) * 100, 2)) for s, (n, k) in cnt.items()},
                                  brier=dict(base=round(brier0, 5), with_yoga=round(brier1, 5)), kept=brier1 < brier0)),
            check=dict(ok=(sc["pool"]["all"]["right"], sc["pool"]["all"]["n"]) == (fp.get("d1_right"), fp.get("d1_calls")),
                       detail=f"pooled same-day calls without the claim {sc['pool']['all']['right']}/{sc['pool']['all']['n']}; the November review's "
                              f"{fp.get('d1_right')}/{fp.get('d1_calls')}"))
    res["both"] = {k: dict(all=judge(v, "all"), rule=judge(v, "rule")) for k, v in both.items()}
    return res


def verdict(res):
    L, N, F = res["long"], res["november"], res["forward"]
    s, x = L["spx"], L["sensex"]
    sm, xm = s["main"], x["main"]
    v = []
    ns, nx = N["markets"]["spx"]["main"], N["markets"]["sensex"]["main"]
    last_nov = max(r["date"] for r in N["days"] if r.get("spx") or r.get("sensex"))
    v.append(f"November 2026 (sessions to {dt.date.fromisoformat(last_nov).day} Nov; yoga at sunrise): S&P right on {ns['all']['right']} of {ns['all']['n']} calls "
             f"({ns['all']['hit']:.0f}%; chance {ns['all']['chance']:.0f}%), Sensex {nx['all']['right']} of {nx['all']['n']} ({nx['all']['hit']:.0f}%; chance "
             f"{nx['all']['chance']:.0f}%). Counting only moves of 0.5% or more: S&P {ns['rule']['right']} of {ns['rule']['n']}, Sensex {nx['rule']['right']} of "
             f"{nx['rule']['n']}. A month gives too few calls to separate skill from luck (p {ns['all']['p']:.2f} and {nx['all']['p']:.2f}): over 26 years, "
             f"{s['months']['chance_pct']}% (S&P) and {x['months']['chance_pct']}% (Sensex) of months would reach 65% by chance alone (a median of "
             f"{s['months']['median_calls']:.0f} calls a month).")
    v.append(f"Long run (20 Nov 2000 – 31 Oct 2026): S&P right {sm['all']['hit']}% of {sm['all']['n']:,} calls (chance {sm['all']['chance']}%), Sensex {xm['all']['hit']}% of "
             f"{xm['all']['n']:,} (chance {xm['all']['chance']}%); with the 0.5% rule {sm['rule']['hit']}% vs {sm['rule']['chance']}% and {xm['rule']['hit']}% vs "
             f"{xm['rule']['chance']}%. No edge, and nothing near 65–74%. The same holds on the S&P 1928–2000 ({L['spx_1928']['main']['all']['hit']}% vs "
             f"{L['spx_1928']['main']['all']['chance']}%), in both halves, with the yoga at the open or for most of the session, and with the Indian almanac's yoga on the S&P. "
             f"No single yoga passes the correction (lowest q {min(y['q'] for m in ('spx', 'sensex') for y in L[m]['yogas'])}), and the claimed list does no better than "
             f"random lists of 3 bullish and 5 bearish yogas ({s['random_lists']['as_good_pct']:.0f}% and {x['random_lists']['as_good_pct']:.0f}% of them do as well).")
    r, rb = x["recent"]["last12"]["all"], x["recent"]["before"]["all"]
    ro = x["recent"]["readings"][KEYS["yo"]]["all"]
    rl = x["rolling12"]
    best = (" the best 12-month stretch in 26 years and" if dt.date.fromisoformat(rl["best_end"]) >= RECENT[1] - dt.timedelta(days=31)
            else f" (the best 12-month stretch, {rl['best']}%, ended {rl['best_end']})")
    v.append(f"Where 65–74% comes from: on the Sensex the list was right {r['hit']}% over the last 12 months (Nov 2025 – Oct 2026; {ro['hit']}% with the yoga at the open),"
             f"{best} higher than {100 - x['recent']['as_good_pct']:.2f}% of random lists of 3 bullish and 5 bearish yogas on the same days. In the 25 years before, "
             f"the same list was right {rb['hit']}% (chance {rb['chance']}%), and the S&P showed nothing even in the last 12 months ({s['recent']['last12']['all']['hit']}%, "
             f"chance {s['recent']['last12']['all']['chance']}%). That is how a list fitted to the last year looks: picking the best 3 bullish and 5 bearish yogas on any one year gave "
             f"{x['fit_next']['fitted_range'][0]:.0f}–{x['fit_next']['fitted_range'][1]:.0f}% that year on the Sensex and {x['fit_next']['next_pooled']}% the year after "
             f"(25 tries, never 65% in a following year); on the S&P {s['fit_next']['fitted_range'][0]:.0f}–{s['fit_next']['fitted_range'][1]:.0f}% and "
             f"{s['fit_next']['next_pooled']}%.")
    am = res.get("all_methods") or {}
    if am.get("markets"):
        B, M = am["both"], am["markets"]
        lay = {mk: M[mk]["model"]["layer"] for mk in MK}
        chv = [c for mk in MK for c in M[mk]["vote"]["changed"]]
        chs = (f"the claim turned {len(chv)} calls into no call" if chv and all(c["after"] == "no call" for c in chv)
               else f"the claim changed {len(chv)} calls")
        same = all((B[k]["all"]["p"] or 1) > 0.05 for k in B)
        v.append(f"With all our methods (a what-if for November): the {len(am['layers'])} day-call methods pooled were right {B['pool']['all']['hit']}% "
                 f"({B['pool']['all']['right']}/{B['pool']['all']['n']}; chance {B['pool']['all']['chance']}%), and {B['pool_y']['all']['hit']}% with the yoga claim added "
                 f"({B['pool_y']['all']['right']}/{B['pool_y']['all']['n']}; chance {B['pool_y']['all']['chance']}%). As one call a day the vote went from "
                 f"{B['vote']['all']['hit']}% to {B['vote_y']['all']['hit']}% ({chs}); in the "
                 f"combined model, where a yoga layer is fitted like the others, from {B['model']['all']['hit']}% to {B['model_y']['all']['hit']}%. The layer moves the "
                 f"chance of a rise by {lay['spx']['states']['Bullish']['shift']:+.1f} points (S&P) and {lay['sensex']['states']['Bullish']['shift']:+.1f} (Sensex) on "
                 f"the claim's bullish days" + (": those days rose less often than usual" if all(lay[mk]["states"]["Bullish"]["shift"] < 0 for mk in MK) else "")
                 + (". None of it differs from chance." if same else "."))
    fs, fx = F["score"]["spx"]["all"], F["score"]["sensex"]["all"]
    if fs["n"] or fx["n"]:
        v.append(f"Forward record from 30 Nov 2026 (after the post): S&P {fs['right']} of {fs['n']}, Sensex {fx['right']} of {fx['n']} so far.")
    else:
        v.append("Forward record: calls from 30 Nov 2026 (the first session after the post) are listed and will be scored as prices arrive; none scored yet.")
    v.append("Status: an outside forecast, checked and scored; not added to the rules.")
    return v


def main():
    set_frame()
    rng = random.Random(SEED)
    res = dict(generated=dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M ET"), claim=CLAIM,
               status="Outside forecast (an X post naming no source): checked and scored, never added to the rules.",
               method=dict(yoga="(sidereal Sun + Moon) / 13°20′, Lahiri; Shukla is the 24th yoga, not Shula (9th)",
                           day="the yoga in force at local sunrise: New York for the S&P, Mumbai for the Sensex (the panchang convention, as our TA/KD yoga rules)",
                           readings="checks: the yoga at the open (09:30 ET, 09:15 IST), for most of the session, and for the S&P the Indian almanac's yoga (Mumbai sunrise)",
                           call="a bullish yoga calls that session up, a bearish one down: close against the previous close; other yogas make no call",
                           scoring="every call (as the post's accuracy reads) and the 0.5% rule (smaller moves too small to count); chance = the share of sessions that "
                                   "went the call's way in the same Nov-Nov year (November and the forward record: that period); two-sided p",
                           markets="the post is about the Nifty 50: the BSE Sensex stands in for it and the S&P 500 for the NYSE"))
    prices, marked, last = {}, [], {}
    for mk, cfg in MK.items():
        prices[mk], m = read_prices(cfg["file"], mk)
        marked += m
        last[mk] = str(prices[mk][-1][0])
    res["prices_to"], res["marked"] = last, marked
    # long records
    long_ = {}
    for mk in MK:
        days = sessions(mk, prices[mk], LO, HI)
        long_[mk] = long_record(mk, days, rng)
    ps = [y["rule"]["p"] for mk in MK for y in long_[mk]["yogas"]]
    for y, q in zip([y for mk in MK for y in long_[mk]["yogas"]], bh(ps)):
        y["q"] = q
    old_rows, _ = read_prices(OLD_FILE)
    old = sessions("spx", old_rows, OLD_LO, OLD_HI, full=False)
    long_["spx_1928"] = dict(window=f"{old[0]['d']} to {old[-1]['d']}", sessions=len(old), main=score(old, "ys", up_shares(old)))
    res["long"] = long_
    # November 2026
    nov = dict(days=[], markets={})
    rows = {}
    for mk in MK:
        ss = sessions(mk, prices[mk], NOV[0], FWD - dt.timedelta(days=1))      # November before the post; 30 Nov is the forward record's
        nov["markets"][mk] = month_block(ss)
        for x in ss:
            rows.setdefault(x["d"], {})[mk] = day_row(mk, x["d"], x)
    d = NOV[0]
    while d <= min(NOV[1], FWD - dt.timedelta(days=1)):
        if d.weekday() < 5:
            nov["days"].append(dict(date=str(d), weekday=f"{d:%a}", **{mk: rows.get(d, {}).get(mk) for mk in MK}))
        d += dt.timedelta(days=1)
    res["november"] = nov
    res["all_methods"] = all_methods(prices, nov)
    # forward record
    FD = load(ROOT / "tools" / "forward_daybyday.py", "fd_yoga")
    fwd = dict(start=str(FWD), calls=[], score={})
    for mk in MK:
        ss = sessions(mk, prices[mk], FWD, FWD_TO)
        got = {x["d"]: x for x in ss}
        sh = up_shares(ss, period=lambda d: "p")
        fwd["score"][mk] = score(ss, "ys", sh, period=lambda d: "p") if ss else dict(all=judge([], "all"), rule=judge([], "rule"))
        d, stop = FWD, max([LIST_TO] + list(got))
        while d <= stop:
            if d.weekday() < 5:
                closed = FD.CLOSED[mk].get(d)
                ent = dict(closed=closed) if closed else day_row(mk, d, got.get(d))
                fwd.setdefault("_rows", {}).setdefault(str(d), {})[mk] = ent
            d += dt.timedelta(days=1)
    fwd["calls"] = [dict(date=k, weekday=f"{dt.date.fromisoformat(k):%a}", **v) for k, v in sorted(fwd.pop("_rows").items())]
    res["forward"] = fwd
    # checks
    checks = []
    nm = [YN[y] for y in sorted(BULL)] + [YN[y] for y in sorted(BEAR)]
    checks.append(dict(name="Yoga names", ok=set(nm) == set(CLAIM["bullish"] + CLAIM["bearish"]) and YN.index("Shukla") == 23 and YN.index("Shula") == 8,
                       detail="the eight yogas map to their panchang numbers; Shukla is the 24th yoga, not Shula (9th)"))
    sample = [(mk, dt.date.fromisoformat(r["date"])) for r in nov["days"] + fwd["calls"][:25] for mk in MK if r.get(mk) and not r[mk].get("closed")]
    bad = [f"{mk} {d}" for mk, d in sample if YN[direct_sunrise_yoga(mk, d)] != (next(r for r in nov["days"] + fwd["calls"] if r["date"] == str(d))[mk]["yoga"])]
    checks.append(dict(name="Sunrise yogas recomputed directly", ok=not bad,
                       detail=f"{len(sample) - len(bad)} of {len(sample)} November and forward sunrise yogas agree with a direct Swiss Ephemeris computation" + (f"; differ: {', '.join(bad)}" if bad else "")))
    want = {mk: sum(1 for r in nov["days"] if dt.date.fromisoformat(r["date"]) not in FD.CLOSED[mk]) for mk in MK}
    have = {mk: sum(1 for r in nov["days"] if r.get(mk)) for mk in MK}
    checks.append(dict(name="November sessions vs holidays", ok=want == have,
                       detail=", ".join(f"{MK[mk]['short']} {have[mk]} sessions (expected {want[mk]})" for mk in MK)))
    cat = (ROOT / "finastro" / "pdfref" / "catalogue.py").read_text()
    checks.append(dict(name="Not a rule", ok="FinAstrology" not in cat, detail="the claim is not in the rule catalogue"))
    res["checks"] = checks
    res["verdict"] = verdict(res)
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "yoga_claim_ET.json"
    p.write_text(json.dumps(res, indent=1, default=str))
    for line in res["verdict"]:
        print("-", line)
    print(f"wrote {p.relative_to(ROOT)}; checks {'all pass' if all(c['ok'] for c in checks) else 'FAIL: ' + ', '.join(c['name'] for c in checks if not c['ok'])}")


if __name__ == "__main__":
    main()
