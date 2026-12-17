import json
import pytest
from tools.phase3b2_prerequisites import verify_probability

def test_missing(tmp_path):
    with pytest.raises(RuntimeError,match="Missing"):
        verify_probability(tmp_path/"missing.json")

@pytest.mark.parametrize("change,match", [({"method":"legacy"},"method"),({"end":"2026-11-22"},"dates"),({"markets":{}},"markets")])
def test_invalid(tmp_path,change,match):
    data=dict(method="phase2",end="2026-11-23",start="2026-09-24",fit_from="2007-01-01",selection="2010-01-01",validation="2013-01-01",markets={m:{"weights":{t:{} for t in ("up1","up5","big")}} for m in ("gold","silver","spx","sensex")})
    p=tmp_path/"probability.json"
    p.write_text(json.dumps(data))
    assert verify_probability(p)["method"]=="phase2"
    data.update(change)
    p.write_text(json.dumps(data))
    with pytest.raises(RuntimeError,match=match):
        verify_probability(p)
