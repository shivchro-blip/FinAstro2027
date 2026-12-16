"""Independent D9 longitude-state scan, not a production detector replay.

One-second sampling bounds detected transitions to one second. Reversible
crossings within a single sample are not excluded; this is a scoped check.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import math
from pathlib import Path

def nav(lon):
    return math.floor((lon % 360)*3/10)%12

def scan(start,end,state):
    previous=state(start)
    edges=[]
    t=start
    while t<end:
        u=min(t+dt.timedelta(seconds=1),end)
        current=state(u)
        if current!=previous:
            edges.append({"left":t.isoformat(),"right":u.isoformat(),"before":previous,"after":current})
        t,previous=u,current
    return edges

def main():
    import swisseph as swe
    from finastro.ephe_manifest import EPHE_FILES
    from tools.phase3b2_event_compare import compare,load
    p=argparse.ArgumentParser()
    p.add_argument("baseline",type=Path);p.add_argument("candidate",type=Path)
    p.add_argument("output",type=Path);a=p.parse_args()
    hashes={}
    for name,want in EPHE_FILES.items():
        got=hashlib.sha256((Path("ephe")/name).read_bytes()).hexdigest()
        if got!=want: raise ValueError("Ephemeris checksum mismatch")
        hashes[name]=got
    swe.set_ephe_path(str(Path("ephe").resolve()))
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags=swe.FLG_SWIEPH|swe.FLG_SIDEREAL|swe.FLG_SPEED
    actual=set()
    bodies={"sun":swe.SUN,"moon":swe.MOON,"mercury":swe.MERCURY,"venus":swe.VENUS}
    def state(t,ids):
        jd=2440587.5+t.timestamp()/86400
        result=[]
        for body in ids:
            x,f=swe.calc_ut(jd,body,flags)
            actual.add(f)
            if f & (swe.FLG_SWIEPH|swe.FLG_MOSEPH|swe.FLG_JPLEPH)!=swe.FLG_SWIEPH or not f&swe.FLG_SIDEREAL:
                raise ValueError("Unexpected ephemeris flags")
            result.append(nav(x[0]))
        return result
    old,h1=load(a.baseline);new,h2=load(a.candidate)
    ledger=compare(old,new)
    cases=[]
    for r in ledger["ledger"]:
        if r["classification"]!="boundary_change_candidate" or abs(r["start_delta_seconds"] or 0)<=30: continue
        x,y=r["original"][0],r["corrected"][0]
        rules=x["rule_ids"]
        if len(rules)!=1 or not rules[0].startswith("ta_d9_"): continue
        ids=[bodies[k] for k in rules[0].removeprefix("ta_d9_").split("_")]
        starts=[dt.datetime.fromisoformat(z["date_time"]["start_UTC"]) for z in (x,y)]
        lo=min(starts)-dt.timedelta(seconds=60);hi=max(starts)+dt.timedelta(seconds=60)
        edges=scan(lo,hi,lambda t:state(t,ids))
        entries=[e for e in edges if e["before"][0]!=e["before"][1] and e["after"][0]==e["after"][1]]
        cases.append({"rule":rules[0],"reported_starts":[t.isoformat() for t in starts],"edges":edges,"entries":entries,
                      "start_errors_seconds":[[(t-dt.datetime.fromisoformat(e["right"])).total_seconds() for e in entries] for t in starts]})
    a.output.write_text(json.dumps({"cases":cases,"count":len(cases),"requested_flags":flags,"actual_flags":sorted(actual),"ephemeris":hashes,"swisseph_version":swe.version,"dataset_hashes":[h1,h2],"tolerance_seconds":1,"scope":"start brackets only; subsecond reversals not excluded"},indent=2))
if __name__=="__main__": main()
