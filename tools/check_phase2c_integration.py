"""Read-only verification after the isolated refresh. Run with normal Python assertions."""
from collections import Counter
from datetime import date, datetime, timedelta
import gzip
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import combined_probability as cp
import forward_daybyday as fd
from finastro.pdfref import bs41_model

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/pdfref"
CACHE = OUT / "backtest"


def read(f):
    with (gzip.open(f, "rt") if f.suffix == ".gz" else f.open()) as stream:
        return json.load(stream)


def check():
    if not __debug__:
        raise RuntimeError("Assertions are required")
    totals = Counter()
    cal = read(OUT / "calendar_2026-11-24_to_2026-12-31_ET.json")
    assert cal["checks"] and all(x["ok"] for x in cal["checks"]), [x for x in cal["checks"] if not x["ok"]]
    totals["calendar checks"] = len(cal["checks"])
    nov = read(OUT / "november_review_2026-11_ET.json")
    assert nov["hist_end"] == "2026-10-31"
    assert nov["check_fd"]["matched"] == nov["check_fd"]["of"] > 0
    totals["November recounts"] = nov["check_fd"]["of"]
    for stem in ("calendar_2026-11-24_to_2026-12-31_ET.html", "calendar_2027_NY_master.html",
                 "calendar_2027_NY_master.ics"):
        page = (OUT / stem).read_bytes()
        assert page == (ROOT / "reports" / stem).read_bytes(), stem
        if stem.endswith(".html"):
            assert all(x not in page.decode() for x in ("None%", "51–55%", "51-55%")), stem
        else:
            assert page.count(b"BEGIN:VEVENT") == page.count(b"END:VEVENT") > 0
            totals["ICS events"] = page.count(b"BEGIN:VEVENT")
    weeks = {}
    for path in sorted(OUT.glob("deep_dive_20??-??-??_to_*_ET.json")):
        w = read(path)
        if not "2026-11-01" <= w["start"] <= "2027-12-31":
            continue
        assert len(w["checks"]) == 4 and all(x["ok"] for x in w["checks"]), path
        totals["weekly checks"] += len(w["checks"])
        for day in w["days"]:
            assert day["date"] not in weeks
            weeks[day["date"]] = day["prob"]
    assert len(weeks) == 426, len(weeks)
    histories = {m: cp.frozen_labels(read(CACHE / f"{m}_label_history.json.gz"), date(2027,12,31))
                 for m in ("gold","silver")}
    charts = {n: (cp.DT.CHARTS[n], cp.natal(cp.DT.CHARTS[n])) for n in ("USA","NYSE")}
    data = cp.build(fd.FIT_END, research_only=True)
    models = {}
    for stop in (date(2026,11,1), fd.FIT_END + timedelta(days=1)):
        for m, layers in cp.RESEARCH.items():
            for target in cp.TARGETS:
                rows = cp.fold(data[m],target,cp.FIT_FROM,stop)
                if target == "up5":
                    assert max(r["end5"] for r in rows) < stop
                _, kept = cp.select(data[m],layers,target)
                models[stop,m,target] = (cp.fit(rows,layers,target,"st_wf"),
                                         cp.fit(rows,kept,target,"st_wf") if kept else None)
    frozen = {x["date"]:x for f in OUT.glob("*_2027_calls_ET.json") for x in read(f)["days"]}
    assert len(frozen) == 365
    batches = [(read(CACHE / "days_2026-11-01_to_2026-11-30.json.gz")["days"],date(2026,11,1)),
               (cal["days"],fd.FIT_END + timedelta(days=1))]
    batches.extend((read(f)["days"],fd.FIT_END+timedelta(days=1)) for f in sorted(CACHE.glob("days_2027-*.json.gz")))
    for days, stop in batches:
        for x in days:
            k = x["date"]
            d = date.fromisoformat(k)
            # Nov 24–30 also appear in the later-fit calendar. Verify both
            # fits but compare each weekly record with its own vintage only.
            if days is not cal["days"] or k >= "2026-12-01":
                assert x["prob"] == weeks.pop(k), k
            if d.year == 2027:
                assert frozen[k]["prob"] == x["prob"] and frozen[k]["signals"] == x["signals"], k
            for e in x["changes"]:
                instant = datetime.fromisoformat(e["utc"])
                for zone, key in (("America/New_York","et"), ("Asia/Kolkata","ist")):
                    local = instant.astimezone(ZoneInfo(zone))
                    assert local.strftime("%d %b %H:%M") in e[key], (k,e)
                totals["ET/IST pairs"] += 1
            raw = bs41_model.evaluate(d)
            ved = cp.vedic_states(d,cp.sky(d),{a:b["ratio"] for a,b in raw["shadbala"].items()},charts)
            assert set(x["prob"]) == {m for m in cp.RESEARCH if d.weekday()<5 and d not in fd.CLOSED[m]}, k
            for m,p in x["prob"].items():
                state = cp.predictive_state(m,d,histories.get(m,{}),cp.v1_state(raw["bias"]),ved)
                assert p["st"] == {"table":"excluded",**state}, (k,m)
                for target in cp.TARGETS:
                    all_model, kept = models[stop,m,target]
                    for mode, model in (("all",all_model),("kept",kept)):
                        expected = round(100*cp.predict(model,dict(st=state)),1) if model else None
                        assert p[mode][target] == expected, (k,m,target,mode)
                    assert p["base"][target] == round(100*all_model["base"],1)
                totals[f"{d.year} {m}"] += 1
    assert not weeks
    print(json.dumps(totals,sort_keys=True))


if __name__ == "__main__":
    check()
