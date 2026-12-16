from tools.phase3b2_event_compare import compare

def row(a,b,rule="R"):
    return dict(rule_id=rule,start=f"2027-01-01T00:{a:02}:00+00:00",end=f"2027-01-01T00:{b:02}:00+00:00")

def test_split_and_order():
    a=[row(0,10),row(20,30)]
    b=[row(0,4),row(5,10),row(20,30)]
    r=compare(a,b)
    assert r["components"]=={"unchanged":1,"split_candidate":1}
    assert r==compare(a[::-1],b[::-1])

def test_shift():
    r=compare([row(0,10)],[row(1,12)])
    assert r["ledger"][0]["start_delta_seconds"]==60
    assert r["ledger"][0]["end_delta_seconds"]==120

def test_duplicates_and_rules():
    r=compare([row(0,10),row(0,10)],[row(0,10),row(0,10,"S")])
    assert r["components"]=={"unchanged":1,"unmatched_baseline":1,"unmatched_candidate":1}

def test_ambiguous():
    assert compare([row(0,10),row(1,11)],[row(2,12),row(3,13)])["components"]=={"unexplained":1}
