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

def bracket_distance(t,edge):
    left,right=(dt.datetime.fromisoformat(edge[k]) for k in ("left","right"))
    return max((left-t).total_seconds(),(t-right).total_seconds(),0)

def assess(starts,ends,edges):
    entries=[e for e in edges if e["before"][0]!=e["before"][1] and e["after"][0]==e["after"][1]]
    exits=[e for e in edges if e["before"][0]==e["before"][1] and e["after"][0]!=e["after"][1]]
    if len(entries)!=1 or len(exits)!=1 or entries[0]["right"]>=exits[0]["right"]:
        return {"status":"unresolved","entries":entries,"exits":exits}
    errors=[[bracket_distance(t,e) for t,e in ((a,entries[0]),(b,exits[0]))] for a,b in zip(starts,ends)]
    return {"status":"unique_sampled_interval","entries":entries,"exits":exits,"errors_seconds":errors,
            "within_one_second":[max(v)<=1 for v in errors]}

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
        lo=min(starts)-dt.timedelta(seconds=60);ends=[dt.datetime.fromisoformat(z["date_time"]["end_UTC"]) for z in (x,y)]
        hi=max(ends)+dt.timedelta(seconds=60)
        edges=scan(lo,hi,lambda t:state(t,ids))
        entries=[e for e in edges if e["before"][0]!=e["before"][1] and e["after"][0]==e["after"][1]]
        cases.append({"assessment":assess(starts,ends,edges),"reported_ends":[t.isoformat() for t in ends],"rule":rules[0],"reported_starts":[t.isoformat() for t in starts],"edges":edges,"entries":entries,
                      "start_errors_seconds":[[(t-dt.datetime.fromisoformat(e["right"])).total_seconds() for e in entries] for t in starts]})
    from collections import Counter
    expected={"ta_d9_moon_mercury":2,"ta_d9_moon_venus":4,"ta_d9_sun_moon":5}
    # Body ordering is immaterial for same-sign conjunctions.
    key=lambda r: tuple(sorted(r.removeprefix("ta_d9_").split("_")))
    if Counter(key(c["rule"]) for c in cases)!=Counter({key(k):v for k,v in expected.items()}):
        raise ValueError("Expected 11 D9 cases not reproduced")
    a.output.write_text(json.dumps({"cases":cases,"count":len(cases),"requested_flags":flags,"actual_flags":sorted(actual),"ephemeris":hashes,"swisseph_version":swe.version,"dataset_hashes":[h1,h2],"tolerance_seconds":1,"scope":"sampled complete reported intervals; clipping and subsecond reversals not excluded"},indent=2))
if __name__=="__main__": main()
