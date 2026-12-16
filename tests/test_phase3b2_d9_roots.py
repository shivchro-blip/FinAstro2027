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
