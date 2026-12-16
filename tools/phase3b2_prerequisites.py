"""Fail-closed staging prerequisite inventory."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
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
    print(json.dumps(verify(ROOT,p.parse_args().revision),indent=2,sort_keys=True))
