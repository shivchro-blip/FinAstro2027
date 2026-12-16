"""Read-only financial sensitivity: reuse captured Phase 3B.2 events and production scorers.

This is NOT causal attribution, a refit, or a complete gold/silver historical replay.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REVISIONS = ("78a23a361e2ccb4c1bce0ddf485d493115795a74",
             "2261f1fb9662e7afb9bbb837cefa4a77b18a0afc")

def captured(directory):
    folder = Path(directory)
    raw = (folder / "historical.json.gz").read_bytes()
    meta = json.loads((folder / "capture.json").read_text())
    rows = json.loads(gzip.decompress(raw))
    sha = hashlib.sha256(raw).hexdigest()
    d = meta["datasets"]["historical"]
    if not isinstance(rows,list) or len(rows) != d["records"] or sha != d["artifact_sha256"] or sha != d["source_sha256"]:
        raise ValueError("Historical capture mismatch: " + str(folder))
    return rows, meta, sha

def classify(tone, ret):
    if tone not in ("Bullish", "Bearish"):
        return "NOT_DIRECTIONAL"
    if ret is None:
        return "NO_DATA"
    if abs(ret) < 0.5:
        return "FLAT"
    return "WORKED" if (ret > 0) == (tone == "Bullish") else "FAILED"

def scorer(market, root):
    sys.path[:0] = [str(root), str(root / "tools")]
    if market in ("spx", "sensex"):
        from tools import backtest_market as B
        m = B.Market(market)
        def one(e):
            r = m.score(e)
            return {"outcome": classify(e["tone"], r["ret"]), "return": r["ret"],
                    "entry": str(r["entry"]), "exit": str(r["exit"]),
                    "basis": r["basis"], "horizon": r["n"]} if r is not None else {"outcome":"NO_DATA"}
        return one, None, root / "build" / "pdfref" / "backtest" / m.cfg["file"]
    from tools import backtest_gold as B
    B.configure_metal(market)
    B.configure(26)
    eligible = {r.id for r in B.M.metal_rules()}
    def one(e):
        row = dict(e)
        for k in ("start", "end"):
            row[k] = dt.datetime.fromisoformat(row[k]) if row.get(k) else None
        row["day"] = dt.date.fromisoformat(row["day"]) if row.get("day") else None
        r = B.score(row)
        return {"outcome": r.get("outcome","NO_DATA"), "return": r.get("ret"),
                "entry": r.get("entry_date"), "exit": r.get("exit_date"),
                "basis": r.get("entry_basis"), "horizon": r.get("n_days"),
                "mode": r.get("mode")}
    return one, eligible, B.PRICES

def aggregate(rows, score, eligible):
    outcomes, per_rule, per_horizon, per_year = Counter(), defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    exposures, errors, signed = Counter(), [], []
    for i,e in enumerate(rows):
        if eligible is not None and e["rule_id"] not in eligible:
            outcomes["OUT_OF_SCOPE_GENERAL_CAPTURE"] += 1
            continue
        if e["tone"] not in ("Bullish","Bearish"):
            outcomes["NOT_DIRECTIONAL"] += 1
            continue
        try:
            result = score(e)
            label = result["outcome"]
        except (ValueError, TypeError, KeyError, IndexError, ZeroDivisionError) as ex:
            result, label = {}, "SCORING_ERROR"
            errors.append({"index":i,"rule_id":e["rule_id"],"error":str(ex)})
        outcomes[label] += 1
        per_rule[e["rule_id"]][label] += 1
        h = "window" if result.get("mode") == "window" else str(result.get("horizon"))
        per_horizon[h][label] += 1
        per_year[(e.get("start") or e.get("day") or "")[:4]][label] += 1
        if label in ("WORKED","FAILED","FLAT"):
            exposures[(result.get("entry"),result.get("exit"),e["tone"])] += 1
            if result.get("return") is not None:
                signed.append(result["return"] * (1 if e["tone"]=="Bullish" else -1))
    return {"outcomes":dict(outcomes),
            "by_rule":{k:dict(v) for k,v in sorted(per_rule.items())},
            "by_horizon":{k:dict(v) for k,v in sorted(per_horizon.items())},
            "by_start_year":{k:dict(v) for k,v in sorted(per_year.items())},
            "gross_signed_return_sum_pct":round(sum(signed),6),
            "gross_signed_return_mean_pct":round(sum(signed)/len(signed),6) if signed else None,
            "unique_session_tone_exposures":len(exposures),
            "duplicate_session_tone_exposures":sum(max(0,n-1) for n in exposures.values()),
            "scoring_error_count":len(errors),"scoring_error_examples":errors[:100]}

def delta(a,b):
    return {k:b.get(k,0)-a.get(k,0) for k in sorted(set(a)|set(b)) if b.get(k,0)!=a.get(k,0)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--candidate",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    x=p.parse_args()
    old,m0,h0=captured(x.baseline)
    new,m1,h1=captured(x.candidate)
    if (m0["revision"],m1["revision"]) != REVISIONS:
        raise ValueError("Capture revisions not pinned")
    ephe={k:v for k,v in m0["inputs"].items() if k.startswith("ephe/")}
    if len(ephe)!=3 or any(m1["inputs"].get(k)!=v for k,v in ephe.items()):
        raise ValueError("Capture ephemeris files differ")
    result={"revisions":list(REVISIONS),"capture_sha256":[h0,h1],
            "records":[len(old),len(new)],"ephemeris_input_hashes":ephe,
            "scorer_revision":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
            "independent_scientific_attribution":"unverified","markets":{}}
    for market in ("gold","silver","spx","sensex"):
        print("Scoring",market,flush=True)
        fn, eligible, price=scorer(market,ROOT)
        a,b=aggregate(old,fn,eligible),aggregate(new,fn,eligible)
        rule_keys=sorted(set(a["by_rule"])|set(b["by_rule"]))
        result["markets"][market]={
            "baseline":a,"candidate":b,"outcome_delta":delta(a["outcomes"],b["outcomes"]),
            "rule_outcome_delta":{k:v for k in rule_keys if (v:=delta(a["by_rule"].get(k,{}),b["by_rule"].get(k,{})))},
            "horizon_outcome_delta":{k:delta(a["by_horizon"].get(k,{}),b["by_horizon"].get(k,{}))
                                     for k in sorted(set(a["by_horizon"])|set(b["by_horizon"]))},
            "gross_signed_return_sum_delta_pct":round(b["gross_signed_return_sum_pct"]-a["gross_signed_return_sum_pct"],6),
            "price_sha256":hashlib.sha256(price.read_bytes()).hexdigest(),
            "price_file":str(price.relative_to(ROOT)),
            "scope":"only general-capture rules also eligible in production metal rules; incomplete" if eligible is not None else "complete general-capture rule set"
        }
    x.output.parent.mkdir(parents=True,exist_ok=True)
    x.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v["outcome_delta"] for k,v in result["markets"].items()},sort_keys=True))

if __name__=="__main__":
    main()
