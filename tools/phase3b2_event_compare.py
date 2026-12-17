"""Conservative event reconciliation. Classifications are structural, not scientific approval."""
import argparse
from collections import defaultdict, Counter
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))

def stamp(s):
    if not s:
        return None
    t=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
    if t.tzinfo is None:
        raise ValueError("Timezone required")
    return t.astimezone(dt.timezone.utc)

def normalize(r):
    w=r.get("date_time",{})
    rules=tuple(sorted(set(r.get("rule_ids",[r.get("rule_id")]))))
    if not all(rules):
        raise ValueError("Missing rule identity")
    # Carried calendar rows lack UTC geometry; do not guess from display text.
    start=stamp(r.get("start") or w.get("start_UTC"))
    end=stamp(r.get("end") or w.get("end_UTC")) or start
    if start and end<start:
        raise ValueError("Reversed interval")
    key=(r.get("source","historical"),rules,tuple(sorted(r.get("markets",[]))))
    identity=hashlib.sha256(canonical(r).encode()).hexdigest()
    return dict(key=key,start=start,end=end,id=identity,raw=r)

def compare(old,new):
    groups=defaultdict(lambda:[[],[]])
    for side,rows in enumerate((old,new)):
        for r in rows:
            n=normalize(r)
            groups[n["key"]][side].append(n)
    ledger=[]
    def emit(a,b,kind):
        def delta(k):
            return (b[0][k]-a[0][k]).total_seconds() if len(a)==len(b)==1 and a[0][k] and b[0][k] else None
        ledger.append(dict(classification=kind,original=[x["raw"] for x in a],corrected=[x["raw"] for x in b],
                           original_ids=[x["id"] for x in a],corrected_ids=[x["id"] for x in b],
                           start_delta_seconds=delta("start"),end_delta_seconds=delta("end"),
                           root_cause="unverified",independent_verification="pending",financial_impact="not assessed"))
    for key,(a,b) in sorted(groups.items()):
        a.sort(key=lambda x:x["id"]); b.sort(key=lambda x:x["id"])
        # Exact multiset matches, including repeated records.
        by=defaultdict(list)
        for x in b: by[x["id"]].append(x)
        left=[]
        for x in a:
            if by[x["id"]]: emit([x],[by[x["id"]].pop()],"unchanged")
            else: left.append(x)
        a=left; b=[x for k in sorted(by) for x in by[k]]
        # Connected bipartite overlap components; no forced nearest match.
        edges=defaultdict(set)
        for i,x in enumerate(a):
            for j,y in enumerate(b):
                if x["start"] and y["start"] and max(x["start"],y["start"])<=min(x["end"],y["end"]):
                    edges[(0,i)].add((1,j)); edges[(1,j)].add((0,i))
        seen=set()
        for node in [(0,i) for i in range(len(a))]+[(1,j) for j in range(len(b))]:
            if node in seen: continue
            todo=[node]; comp=set()
            while todo:
                n=todo.pop()
                if n in comp: continue
                comp.add(n); todo.extend(edges[n]-comp)
            seen.update(comp)
            aa=[a[i] for s,i in sorted(comp) if s==0]; bb=[b[i] for s,i in sorted(comp) if s==1]
            kind="unexplained"
            if not aa: kind="unmatched_candidate"
            elif not bb: kind="unmatched_baseline"
            elif len(aa)==len(bb)==1:
                x,y=aa[0],bb[0]
                if x["start"]!=y["start"] or x["end"]!=y["end"]: kind="boundary_change_candidate"
                else: kind="metadata_change_candidate"
            elif len(aa)==1: kind="split_candidate"
            elif len(bb)==1: kind="merge_candidate"
            emit(aa,bb,kind)
    assert sum(len(x["original"]) for x in ledger)==len(old)
    assert sum(len(x["corrected"]) for x in ledger)==len(new)
    return {"baseline":len(old),"candidate":len(new),"components":dict(Counter(x["classification"] for x in ledger)),"ledger":ledger}

def load(p):
    raw=p.read_bytes()
    data=json.loads(gzip.decompress(raw) if p.suffix==".gz" else raw)
    return (data["events"] if isinstance(data,dict) else data),hashlib.sha256(raw).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("baseline",type=Path); p.add_argument("candidate",type=Path); p.add_argument("output",type=Path)
    a=p.parse_args()
    old,h1=load(a.baseline); new,h2=load(a.candidate)
    result=compare(old,new)
    result.update(baseline_sha256=h1,candidate_sha256=h2)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__": main()
