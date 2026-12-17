"""Independent K-B2 contact check; no production predicate or snapshot."""
import datetime as dt
import hashlib
import json
from pathlib import Path

def contacts(sun,moon,jupiter):
    sign=lambda x:int((x%360)//30)
    waxing=(moon-sun)%360<180
    return [waxing and (sign(sun)-sign(moon))%12==6,
            (sign(sun)-sign(jupiter))%12 in (4,6,8)]

def main():
    import swisseph as swe
    from finastro.ephe_manifest import EPHE_FILES
    from tools.phase3b2_d9_roots import scan
    hashes={name:hashlib.sha256((Path("ephe")/name).read_bytes()).hexdigest() for name in EPHE_FILES}
    if hashes!=EPHE_FILES: raise ValueError("Ephemeris mismatch")
    swe.set_ephe_path(str(Path("ephe").resolve()))
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags=swe.FLG_SWIEPH|swe.FLG_SIDEREAL|swe.FLG_SPEED
    actual=set()
    def state(t):
        lon=[]
        for body in (swe.SUN,swe.MOON,swe.JUPITER):
            x,f=swe.calc_ut(2440587.5+t.timestamp()/86400,body,flags)
            if f&(swe.FLG_SWIEPH|swe.FLG_MOSEPH|swe.FLG_JPLEPH)!=swe.FLG_SWIEPH or not f&swe.FLG_SIDEREAL:
                raise ValueError("Unexpected flags")
            actual.add(f);lon.append(x[0])
        return contacts(*lon)
    start=dt.datetime.fromisoformat("2006-01-14T09:00:00+00:00")
    end=start+dt.timedelta(hours=1)
    midpoint=dt.datetime.fromisoformat("2006-01-14T09:39:35.5+00:00")
    result={"rule":"user_k_b2_sun_aspected_by_benefic","source":"docs/phase3b_midpoint_checks.csv",
            "reported_window":["2006-01-14T09:31:03+00:00","2006-01-14T09:48:08+00:00"],
            "initial":state(start),"midpoint":state(midpoint),"final":state(end),"edges":scan(start,end,state),
            "contact_order":["waxing_moon_opposition","jupiter_aspect"],"requested_flags":flags,"actual_flags":sorted(actual),
            "ephemeris":hashes,"version":swe.version,"scope":"one-second sampled contact transitions; subsecond reversals not excluded"}
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
