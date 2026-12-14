"""Re-score the archived directional events, without modifying the source JSON."""
import collections
import datetime as dt
import json
import statistics
import backtest_gold as b
from finastro.pdfref import engine, catalogue, user_rules


def events(old):
    for row in old:
        if row["tone"] not in ("Bullish", "Bearish"):
            continue
        r = {k:row[k] for k in ("rule_id","tone","day","start","end")}
        for k in ("start","end","day"):
            if r[k]:
                r[k] = (dt.date if k=="day" else dt.datetime).fromisoformat(r[k])
        if r["rule_id"].startswith("ta_s34b08"):
            # Archived B8 is the enclosing Jupiter sign span.
            start = r["start"].astimezone(dt.timezone.utc)
            end = r["end"].astimezone(dt.timezone.utc)
            grid = engine.Grid(start, end)
            if grid.times[-1] < end:
                grid.times.append(end)
            for w in engine.spans(grid, catalogue._b8):
                yield dict(r, start=w.start, end=w.end)
        else:
            yield r
    if b.METAL == "gold":
        p = user_rules._contacts((), True)
        for stamp in ("2006-01-14T09", "2007-06-15T03", "2012-09-16T02", "2020-10-16T19"):
            t = dt.datetime.fromisoformat(stamp).replace(tzinfo=dt.timezone.utc)
            w, = engine.spans(engine.Grid(t,t+dt.timedelta(hours=1)),p)
            if not any(x["rule_id"]=="user_u2_waxing_moon" and
                       dt.datetime.fromisoformat(x["start"]) <= w.start < dt.datetime.fromisoformat(x["end"])
                       for x in old):
                yield dict(rule_id="user_u2_waxing_moon", tone="Bullish", day=None, start=w.start,end=w.end)


def replay(metal):
    b.configure_metal(metal)
    b.configure(26)
    b.BASE_Y = {i:{} for i in range(26)}
    src = json.loads((b.ROOT/"build"/"pdfref"/f"{metal}_backtest_2000-11-20_to_2026-11-20_ET.json").read_text())
    new = collections.defaultdict(list)
    for r in events(src["events"]):
        b.score(r)
        if r["outcome"] in ("WORKED","FAILED"):
            new[r["rule_id"]].append((r["outcome"]=="WORKED",
                b.base_for(r["n_days"], r["tone"],r["year"],r["day"] is not None)))
    for old in src["rules"]:
        k = old["rule_id"]
        rows = new[k]
        if rows:
            wins,base = zip(*rows)
            print(metal,k,old["worked"],old["worked"]+old["failed"],old["base_rate"],
                  sum(wins),len(rows),round(100*statistics.mean(base),2),sep=",")


if __name__=="__main__":
    if engine.E.init() != "swisseph_files":
        raise RuntimeError("Run tools/fetch_ephe.py first")
    print("market,rule,old_wins,old_decisive,old_base_pct,new_wins,new_decisive,new_base_pct")
    for metal in ("gold","silver"):
        replay(metal)
