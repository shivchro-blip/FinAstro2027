from pathlib import Path
import importlib.util

path=Path(__file__).resolve().parents[1]/"tools"/"phase3b2_financial_replay.py"
spec=importlib.util.spec_from_file_location("replay",path)
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

def test_fixed_thresholds():
    assert [r.classify("Bullish",v) for v in (None,0.49,0.5,-0.5,1)]==["NO_DATA","FLAT","WORKED","FAILED","WORKED"]
    assert r.classify("Bearish",-0.5)=="WORKED"
    assert r.classify("Mixed",100)=="NOT_DIRECTIONAL"

def test_aggregation_and_duplicate_exposures():
    rows=[{"rule_id":"r","tone":"Bullish"},{"rule_id":"r","tone":"Bullish"},{"rule_id":"q","tone":"Bearish"},{"rule_id":"other","tone":"Mixed"}]
    def score(_):return {"outcome":"WORKED","return":1.2,"entry":"2001-01-01","exit":"2001-01-05","horizon":5}
    a=r.aggregate(rows,score,{"r","q"})
    assert a["outcomes"]=={"WORKED":3,"OUT_OF_SCOPE_GENERAL_CAPTURE":1}
    assert a["duplicate_session_tone_exposures"]==1
    assert a["by_horizon"]["5"]["WORKED"]==3

def test_delta():
    assert r.delta({"WORKED":2,"FLAT":3},{"WORKED":4,"FAILED":2})=={"FAILED":2,"FLAT":-3,"WORKED":2}
