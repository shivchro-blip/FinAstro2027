"""Phase 3B.2 closure audit screens (independent checker; writes docs/phase3b2_closure_screens.json).

1. shadbala/bs41: returned backend flags of every Swiss call over 2000-2027, plus fault injection (Swiss
   path changed in-process after init).
2. Remaining astronomical primitives in the committed astronomy layers, against an independent ephemeris:
   astropy's builtin (ERFA epv00 Sun/Earth, moon98 Moon, plan94 planets), offline IERS. Swiss is used only
   for the Lahiri frame offset (Swiss tropical no-nutation minus Swiss sidereal Sun longitude at the same
   instant). Each layer instant is compared through the angular (or altitude) residual at that instant,
   converted to seconds with the numerical rate. A bounded screen, not a proof of universal correctness.

    python tools/phase3b2_closure_screens.py
"""
import collections, datetime as dt, glob, json, os, sys, time, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")
import swisseph as swe
from finastro import ephem as E
from finastro.config import CONF

E.init()
OUT = ROOT / "docs" / "phase3b2_closure_screens.json"
report = dict(tool="tools/phase3b2_closure_screens.py", swisseph=swe.version, screens={})

# ---------------------------------------------------------------- 1. shadbala / bs41
from finastro.pdfref import shadbala as SB, bs41_model as M
real = swe.calc_ut
stats = collections.Counter(); bad = []
def hook(jd, body, flags=swe.FLG_SWIEPH | swe.FLG_SPEED):
    v, r = real(jd, body, flags)
    stats["calls"] += 1
    if not r & swe.FLG_SWIEPH:
        bad.append([jd, body, flags, r])
    return v, r
swe.calc_ut = hook
t = time.time(); d = dt.date(2000, 1, 1); n = 0
try:
    while d <= dt.date(2027, 12, 31):
        M.evaluate(d); n += 1; d += dt.timedelta(days=1)
finally:
    swe.calc_ut = real
sb = dict(days=n, swiss_calls=stats["calls"], non_file_results=len(bad), seconds=round(time.time() - t, 1))
swe.set_ephe_path("/nonexistent_finastro_ephe")
try:
    SB.build_chart(dt.datetime(2027, 1, 4, 12, tzinfo=dt.timezone.utc), 40.7, -74.0)
    sb["fault_injection"] = "build_chart returned (silent fallback)"
except RuntimeError as exc:
    sb["fault_injection"] = "RuntimeError: " + str(exc)[:110]
finally:
    swe.set_ephe_path(E._CONFIGURED_PATH)
report["screens"]["shadbala_bs41_backend"] = sb
print("shadbala", sb, flush=True)

# ---------------------------------------------------------------- 2. primitives vs astropy
from astropy.utils import iers
iers.conf.auto_download = False; iers.conf.auto_max_age = None
from astropy.time import Time
import astropy
import astropy.units as u
from astropy.coordinates import get_body, EarthLocation, AltAz, GeocentricMeanEcliptic, solar_system_ephemeris
solar_system_ephemeris.set("builtin")
report["independent_ephemeris"] = f"astropy {astropy.__version__} builtin (ERFA epv00 / moon98 / plan94), offline IERS"
recs = {}
for f in sorted(glob.glob(str(ROOT / "build" / "astronomy_*.json"))):
    for r in json.load(open(f))["records"]:
        recs.setdefault(r["id"], r)
report["layer_records"] = len(recs)
report["layer_years"] = sorted(int(Path(f).stem.split("_")[1]) for f in glob.glob(str(ROOT / "build" / "astronomy_*.json")) if Path(f).stem.split("_")[1].isdigit())
# Only 2025-2027 are tracked; build the rest first with tools/build_year.py <year> (about 12 s each) for the full range.
EPS = 30.0
def t_of(r): return dt.datetime.fromisoformat(r["time"]["t_start_utc"].replace("Z", "+00:00"))
def jd(t): return swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600)
def ayan(ts):
    return np.array([(E.calc_ut_checked(jd(t), swe.SUN, swe.FLG_SWIEPH | swe.FLG_NONUT)[0][0]
                      - E.calc_ut_checked(jd(t), swe.SUN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0]) % 360 for t in ts])
def trop(body, ts):
    T = Time(ts, scale="utc")
    return get_body(body, T).transform_to(GeocentricMeanEcliptic(equinox=T)).lon.deg
def later(ts): return (Time(ts, scale="utc") + EPS * u.s).datetime
def wrap(x): return (np.asarray(x) + 180) % 360 - 180
def summary(res_s, **extra):
    a = np.abs(np.asarray(res_s, dtype=float))
    s = dict(n=int(a.size))
    if a.size:
        s.update(max_abs_s=round(float(a.max()), 2), p95_abs_s=round(float(np.percentile(a, 95)), 2),
                 median_abs_s=round(float(np.median(a)), 2), within_1s=int((a <= 1).sum()), within_30s=int((a <= 30).sum()))
    s.update(extra)
    return s
def screen(name, sel, value, step, **extra):
    rs = [r for r in recs.values() if sel(r)]
    if not rs:
        report["screens"][name] = dict(n=0); return
    ts = [t_of(r) for r in rs]
    v0, v1 = value(ts), value(later(ts))
    rate = wrap(v1 - v0) / EPS
    st = np.broadcast_to(np.asarray(step, dtype=float), v0.shape)
    resid = wrap(v0 - np.round(v0 / st) * st)
    report["screens"][name] = summary(resid / rate, max_abs_arcsec=round(float(np.abs(resid).max() * 3600), 2), **extra)
    print(name, report["screens"][name], flush=True)
def sid(body):
    def f(ts): return (trop(body, ts) - ayan(ts)) % 360
    return f
def elong(ts): return (trop("moon", ts) - trop("sun", ts)) % 360
def yoga(ts): return (trop("moon", ts) + trop("sun", ts) - 2 * ayan(ts)) % 360
slow_note = "plan94 accuracy is a few arcseconds; at outer-planet speeds 1 arcsec is minutes to hours, so seconds are not meaningful"
for body in ("Jupiter", "Saturn", "Uranus", "Neptune"):
    for cls, step in (("sign_ingress", 30.0), ("nakshatra_ingress", 360 / 27)):
        screen(f"{body} {cls}", lambda r, b=body, c=cls: r["event_class"] == c and r["bodies"] == [b], sid(body.lower()), step,
               note=slow_note if body in ("Uranus", "Neptune") else "plan94")
report["screens"]["Pluto ingresses"] = dict(n=sum(1 for r in recs.values() if r["bodies"] == ["Pluto"]),
    status="not independently checked: Pluto is outside plan94 and no JPL kernel is reachable here")
screen("Sun sign ingress (Sankranti)", lambda r: r["event_class"] == "sign_ingress" and r["bodies"] == ["Sun"], sid("sun"), 30.0)
screen("Moon sign ingress", lambda r: r["event_class"] == "sign_ingress" and r["bodies"] == ["Moon"], sid("moon"), 30.0)
screen("Moon nakshatra ingress", lambda r: r["event_class"] == "nakshatra_ingress" and r["bodies"] == ["Moon"], sid("moon"), 360 / 27)
screen("tithi ingress", lambda r: r["event_class"] == "tithi_ingress", elong, 12.0)
screen("karana ingress", lambda r: r["event_class"] == "karana_ingress", elong, 6.0)
screen("yoga ingress", lambda r: r["event_class"] == "yoga_ingress", yoga, 360 / 27)

def altitude(body, T, el):
    return get_body(body, T, el).transform_to(AltAz(obstime=T, location=el, pressure=0 * u.hPa)).alt.deg
for cls in ("sunrise", "sunset"):
    for key, loc in CONF["locations"].items():
        rs = [r for r in recs.values() if r["event_class"] == cls and r["id"].endswith(":" + key)]
        if not rs: continue
        el = EarthLocation(lat=loc["lat"] * u.deg, lon=loc["lon"] * u.deg, height=loc.get("alt", 0) * u.m)
        T = Time([t_of(r) for r in rs], scale="utc")
        a0, a1 = altitude("sun", T, el), altitude("sun", T + EPS * u.s, el)
        report["screens"][f"{cls} {key}"] = summary(-a0 / ((a1 - a0) / EPS), max_abs_alt_arcsec=round(float(np.abs(a0).max() * 3600), 2),
            convention="disc centre, no refraction (finastro/panchang.py); layer times are whole seconds")
        print(cls, key, report["screens"][f"{cls} {key}"], flush=True)

from finastro import combustion as CB
mum = CONF["locations"]["mumbai"]; el = EarthLocation(lat=mum["lat"] * u.deg, lon=mum["lon"] * u.deg, height=0 * u.m)
def crossing(body, j):
    T = Time(j, format="jd", scale="utc")
    a0, a1 = altitude(body, T, el), altitude(body, T + EPS * u.s, el)
    return j - (a0 / ((a1 - a0) / EPS)) / 86400
rows = []
for r in sorted((r for r in recs.values() if r["event_class"] == "combustion"), key=t_of):
    body = r["bodies"][0]
    day = (t_of(r) + dt.timedelta(hours=5, minutes=30)).date()     # the record's IST civil day
    morning = r["astronomy"].get("elongation", 0) < 0
    sw = CB.kalamsha(day, body, morning)
    p = crossing(body.lower(), CB._rise_or_set(day, body, morning, mum)); s = crossing("sun", CB._rise_or_set(day, "Sun", morning, mum))
    ind = ((((s - p) if morning else (p - s)) * 360 + 180) % 360) - 180
    rows.append(dict(id=r["id"], day=str(day), swiss=round(float(sw), 4), independent=round(float(ind), 4), diff_deg=round(float(ind - sw), 4)))
dd = np.abs([x["diff_deg"] for x in rows])
report["screens"]["combustion kalamsha on record days (Mumbai)"] = dict(n=len(rows), max_abs_diff_deg=round(float(dd.max()), 4),
    note="1 deg of kalamsha = 4 min; thresholds are calibrated to 1-2 day precision (config combustion.precision_days)",
    worst=sorted(rows, key=lambda x: -abs(x["diff_deg"]))[:3])
print("combustion", report["screens"]["combustion kalamsha on record days (Mumbai)"], flush=True)
report["scope"] = (f"Bounded screen of the astronomy layers {report['layer_years'][0]}-{report['layer_years'][-1]} (records de-duplicated by id; "
                   "2025-2027 tracked, earlier years rebuilt locally). Aspects are whole-sign "
                   "drishti, a function of sign indices, so they inherit the sign-ingress results; exact-degree, latitude and "
                   "station tolerances are not re-derived here.")
OUT.write_text(json.dumps(report, indent=1) + "\n")
print("written", OUT)
