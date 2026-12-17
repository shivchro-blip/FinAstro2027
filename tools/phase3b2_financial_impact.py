"""Phase 3B.2 Workstream F: rule-level financial impact of the boundary fix.

Read-only. Compares the outcome files that a baseline tree and a candidate tree
produced with their own ``tools/refresh_all.py`` on the same committed prices.
Nothing is refitted: every number here was produced by the unchanged scoring
code; this tool only lines them up and counts changes.

  python tools/phase3b2_financial_impact.py --base TREE --cand TREE --out out.json
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib

P = "build/pdfref/"
STAT = ("n", "worked", "failed", "flat", "hit_rate", "base_rate", "avg_dir_ret", "p_value", "verdict", "status", "q_value")
MARKETS = ("spx", "sensex", "gold", "silver")
METAL_FILES = {"gold": P + "gold_backtest_2000-11-20_to_2026-11-20_ET.json",
               "silver": P + "silver_backtest_2000-11-20_to_2026-11-20_ET.json"}
TABLE_FILES = {"gold": P + "signal_table_test_2000-2026_ET.json",
               "silver": P + "silver_signal_table_test_2000-2026_ET.json"}


def load(tree, rel):
    p = pathlib.Path(tree) / rel
    return json.loads(p.read_text()) if p.exists() else None


def rule_rows(d, key):
    out = {}
    for r in d["rules"]:
        for m in MARKETS:
            if isinstance(r.get(m), dict):
                out[(r.get(key) or r.get("rule_id"), m)] = r[m]
    return out


def diff_rules(b, c, key):
    rb, rc = rule_rows(b, key), rule_rows(c, key)
    changes, counts = [], collections.Counter()
    for k in sorted(set(rb) | set(rc)):
        x, y = rb.get(k, {}), rc.get(k, {})
        d = {f: [x.get(f), y.get(f)] for f in STAT if x.get(f) != y.get(f)}
        if d:
            counts[k[1]] += 1
            changes.append(dict(rule=k[0], market=k[1], **{f: v for f, v in d.items()}))
    flips = [r for r in changes if "verdict" in r or "status" in r]
    sig = [r for r in changes if "p_value" in r and r["p_value"][0] is not None and r["p_value"][1] is not None
           and (r["p_value"][0] < 0.05) != (r["p_value"][1] < 0.05)]
    return dict(rule_market_pairs=[len(rb), len(rc)], changed_by_market=dict(counts),
                verdict_or_status_changes=flips, p05_crossings=sig, changes=changes)


def market_summary(b, c):
    out = {}
    for m in set(b["markets"]) | set(c["markets"]):
        x, y = b["markets"].get(m, {}), c["markets"].get(m, {})
        out[m] = {k: [x.get(k), y.get(k)] for k in sorted(set(x) | set(y))
                  if k not in ("walk_forward", "best", "name", "symbol", "instrument") and x.get(k) != y.get(k)}
        wx, wy = x.get("walk_forward"), y.get("walk_forward")
        if wx != wy and wx and wy:
            out[m]["walk_forward"] = {k: [wx.get(k), wy.get(k)] for k in wx if k != "rules" and wx.get(k) != wy.get(k)}
    return out


def metal_summary(b, c):
    rb = {r.get("id", r.get("rule_id")): r for r in b["rules"]}
    rc = {r.get("id", r.get("rule_id")): r for r in c["rules"]}
    ch = []
    for k in sorted(set(rb) | set(rc)):
        d = {f: [rb.get(k, {}).get(f), rc.get(k, {}).get(f)] for f in STAT + ("p_value_fail", "years_wrong")
             if rb.get(k, {}).get(f) != rc.get(k, {}).get(f)}
        if d:
            ch.append(dict(rule=k, **d))
    return dict(events=[len(b["events"]), len(c["events"])], totals=[b.get("totals"), c.get("totals")],
                rule_changes=ch, verdict_changes=[r for r in ch if "verdict" in r])


def table_summary(b, c):
    out = {}
    for sect in ("pooled", "day_share", "n_leads_h1", "fast_h1"):
        if b.get(sect) != c.get(sect):
            out[sect] = [b.get(sect), c.get(sect)]
    for sect in ("in_sample", "in_sample_2013", "walk_forward", "source_only"):
        kb = {(r["signal"], r["strength"]): r for r in b.get(sect, [])}
        kc = {(r["signal"], r["strength"]): r for r in c.get(sect, [])}
        rows = []
        for k in sorted(set(kb) | set(kc)):
            if kb.get(k) != kc.get(k):
                rows.append(dict(label=" ".join(k), base=kb.get(k), cand=kc.get(k)))
        if rows:
            out[sect] = rows
    rb = {r["date"]: (r["sig"], r["st"]) for r in b.get("recent", [])}
    rc = {r["date"]: (r["sig"], r["st"]) for r in c.get("recent", [])}
    out["recent_label_changes"] = [dict(date=d, base=rb.get(d), cand=rc.get(d))
                                   for d in sorted(set(rb) | set(rc)) if rb.get(d) != rc.get(d)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--cand", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = {"scope": "read-only comparison of unchanged scoring code outputs; no refit"}
    for name, rel, key in (("market_backtest", P + "market_backtest_2000-2026_ET.json", "rule_id"),
                           ("calendar_rules_backtest", P + "calendar_rules_backtest_2000-2026_ET.json", "key")):
        b, c = load(a.base, rel), load(a.cand, rel)
        res[name] = dict(markets=market_summary(b, c), **diff_rules(b, c, key))
    for m, rel in METAL_FILES.items():
        res[f"{m}_backtest"] = metal_summary(load(a.base, rel), load(a.cand, rel))
    for m, rel in TABLE_FILES.items():
        res[f"{m}_signal_table"] = table_summary(load(a.base, rel), load(a.cand, rel))
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str))
    short = {k: {kk: (len(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()
                 if kk in ("changed_by_market", "verdict_or_status_changes", "p05_crossings", "events",
                           "verdict_changes", "recent_label_changes", "rule_market_pairs")}
             for k, v in res.items() if isinstance(v, dict)}
    print(json.dumps(short, indent=1))


if __name__ == "__main__":
    main()
