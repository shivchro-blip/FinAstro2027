from tools.phase3b2_boundary_delta_audit import audit

def test_signed_delta_and_risk():
    a={"rule_ids":["R"],"date_time":{"kind":"window","start_UTC":"2027-01-01T00:00:00+00:00"}}
    b={"rule_ids":["R"],"date_time":{"kind":"window","start_UTC":"2027-01-01T00:01:00+00:00"}}
    r=audit([{"classification":"boundary_change_candidate","original":[a],"corrected":[b]}])
    assert r["start_UTC"]["median"]==60
    assert r["end_UTC"]["count"]==0
    assert len(r["risk_rows"])==1
