"""Read-only structural boundary diagnostics; no detector or financial inference."""
import argparse
from collections import Counter
import datetime as dt
import gzip
import json
import statistics
from pathlib import Path

def audit(ledger):
    out={}
    pairs=[r for r in ledger if r["classification"]=="boundary_change_candidate"]
    out["pairs"]=len(pairs)
    out["kinds"]=dict(Counter(r["original"][0]["date_time"]["kind"] for r in pairs))
    out["risk_rows"]=[]
    for key in ("start_UTC","end_UTC"):
        values=[]
        for r in pairs:
            a,b=r["original"][0],r["corrected"][0]
            s,t=a["date_time"].get(key),b["date_time"].get(key)
            if not s or not t: continue
            delta=(dt.datetime.fromisoformat(t)-dt.datetime.fromisoformat(s)).total_seconds()
            values.append(delta)
            if abs(delta)>30:
                out["risk_rows"].append(dict(rule_ids=a["rule_ids"],boundary=key,original=s,corrected=t,delta_seconds=delta))
        out[key]=dict(count=len(values),minimum=min(values,default=None),maximum=max(values,default=None),
                      median=statistics.median(values) if values else None,
                      buckets=dict(Counter("zero" if v==0 else "up_to_1" if abs(v)<=1 else "up_to_30" if abs(v)<=30 else "over_30" for v in values)))
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("ledger",type=Path);a=p.parse_args()
    with gzip.open(a.ledger,"rt") as f: print(json.dumps(audit(json.load(f)["ledger"]),indent=2,sort_keys=True))
