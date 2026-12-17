"""Fail-closed staging prerequisite inventory."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def verify_probability(path, end="2026-11-23"):
    import datetime as dt
    if not path.is_file():
        raise RuntimeError("Missing combined probability prerequisite: "+str(path))
    data=json.loads(path.read_text())
    if data.get("method")!="phase2":
        raise RuntimeError("Incompatible combined probability method; expected phase2")
    expected={"end":end,"start":str(dt.date.fromisoformat(end)-dt.timedelta(days=60)),
              "fit_from":"2007-01-01","selection":"2010-01-01","validation":"2013-01-01"}
    if any(data.get(k)!=v for k,v in expected.items()):
        raise RuntimeError("Stale or incompatible combined probability dates")
    if set(data.get("markets",{}))!={"gold","silver","spx","sensex"}:
        raise RuntimeError("Incomplete combined probability markets")
    for market in data["markets"].values():
        if set(market.get("weights",{}))!={"up1","up5","big"}:
            raise RuntimeError("Incomplete combined probability weights")
    return {"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"metadata":expected,"method":"phase2"}

def verify(root, revision):
    root=Path(root)
    cache=root/"build/pdfref/backtest"
    event=cache/"market_events_2000-2026.json.gz"
    paths=[event, *(cache/"calendar_verdicts"/f"{y}.json.gz" for y in range(2000,2027)),
           *(cache/f"{m}_label_history.json.gz" for m in ("gold","silver")),
           *(root/"build"/f"astronomy_{y}.json" for y in range(1999,2028)),
           *(root/"ephe"/n for n in ("sepl_18.se1","semo_18.se1","seas_18.se1"))]
    missing=[str(p.relative_to(root)) for p in paths if not p.is_file()]
    if missing:
        raise RuntimeError("Missing historical prerequisites: "+", ".join(missing))
    if revision=="candidate":
        from finastro.cache_identity import require_compatible
        require_compatible(event,root)
    out={}
    for p in paths:
        raw=p.read_bytes()
        row={"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)}
        if p.suffix==".gz":
            data=json.loads(gzip.decompress(raw))
            if not data:
                raise RuntimeError(f"Empty historical prerequisite: {p}")
            row["records"]=len(data)
            if p==event:
                row["first_start"]=min(x["start"] for x in data)
                row["last_start"]=max(x["start"] for x in data)
            if p.name.endswith("_label_history.json.gz"):
                if data.get("schema")!="frozen-v2" or data.get("through")!="2027-12-31":
                    raise RuntimeError(f"Incompatible label history: {p}")
        out[str(p.relative_to(root))]=row
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--revision",choices=["baseline","candidate"],required=True)
    p.add_argument("--probability-only",action="store_true")
    a=p.parse_args()
    result=verify_probability(ROOT/"build/pdfref/combined_probability_60d_ET.json") if a.probability_only else verify(ROOT,a.revision)
    print(json.dumps(result,indent=2,sort_keys=True))
