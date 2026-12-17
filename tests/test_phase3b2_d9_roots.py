import datetime as dt
from tools.phase3b2_d9_roots import nav,scan

def test_wrap():
    assert nav(359.999)==11
    assert nav(360)==0
    assert nav(-0.001)==11

def test_multiple_transitions():
    t=dt.datetime(2027,1,1,tzinfo=dt.timezone.utc)
    edges=scan(t,t+dt.timedelta(seconds=4),lambda x:int((x-t).total_seconds())%2)
    assert len(edges)==4

def test_ambiguous_or_missing_roots():
    from tools.phase3b2_d9_roots import assess
    assert assess([],[],[])["status"]=="unresolved"

def test_bracket_distance():
    from tools.phase3b2_d9_roots import bracket_distance
    t=dt.datetime(2027,1,1,tzinfo=dt.timezone.utc)
    e={"left":t.isoformat(),"right":(t+dt.timedelta(seconds=1)).isoformat()}
    assert bracket_distance(t,e)==0
    assert bracket_distance(t+dt.timedelta(seconds=3),e)==2
