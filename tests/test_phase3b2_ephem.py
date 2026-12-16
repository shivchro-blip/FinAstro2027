"""Fail-closed ephemeris backend and process isolation tests.

These tests must run with the pinned ephemeris files fetched by CI.
"""
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

import pytest
import swisseph as swe

from finastro import ephem as E

UTC = dt.timezone.utc
ROOT = Path(__file__).resolve().parents[1]


def test_required_swiss_files_and_returned_flags():
    assert E.init() == "swisseph_files"
    jd = E.to_jd(dt.datetime(2027, 1, 15, tzinfo=UTC))
    for body in (swe.SUN, swe.MOON, swe.MARS, swe.MEAN_NODE):
        vals, returned = E.calc_ut_checked(jd, body, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        assert returned & swe.FLG_SWIEPH
        assert 0 <= vals[0] < 360


def test_cannot_request_moshier_implicitly():
    E.init()
    with pytest.raises(RuntimeError, match="Moshier"):
        E.calc_ut_checked(E.to_jd(dt.datetime(2027, 1, 15, tzinfo=UTC)), swe.SUN,
                          swe.FLG_MOSEPH)


def test_actual_fallback_cannot_be_ignored(monkeypatch):
    E.init()
    monkeypatch.setattr(E.swe, "calc_ut", lambda *args: ((0, 0, 1, 0, 0, 0), swe.FLG_MOSEPH))
    with pytest.raises(RuntimeError, match="fallback"):
        E.calc_ut_checked(E.to_jd(dt.datetime(2027, 1, 15, tzinfo=UTC)),
                          swe.SUN, swe.FLG_SIDEREAL)


def test_changed_ephemeris_path_is_rejected(monkeypatch, tmp_path):
    E.init()
    monkeypatch.setenv(E.CONF["ephemeris"]["se_ephe_path_env"], str(tmp_path))
    with pytest.raises(RuntimeError, match="path changed"):
        E.init()


def test_fresh_process_execution_order_deterministic():
    script = """
import datetime as dt, json, sys
from finastro import ephem as E
t = dt.datetime(2027,1,15,12,tzinfo=dt.timezone.utc)
order = sys.argv[1].split(',')
d = {b: E.position(t,b).lon for b in order}
print(json.dumps({b:d[b] for b in sorted(d)},sort_keys=True))
"""
    env = dict(os.environ)
    env.pop(E.CONF["ephemeris"]["se_ephe_path_env"], None)
    one = subprocess.check_output([sys.executable, "-c", script, "Sun,Moon,Mars,Rahu"],
                                  cwd=ROOT, env=env, text=True)
    two = subprocess.check_output([sys.executable, "-c", script, "Rahu,Mars,Moon,Sun"],
                                  cwd=ROOT, env=env, text=True)
    assert one == two

def test_production_manifest_matches_downloader():
    from finastro.ephe_manifest import EPHE_FILES
    from tools.fetch_ephe import FILES
    assert EPHE_FILES == FILES


def test_ephemeris_hash_validation_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setattr(E, "EPHE_FILES", {"test.se1": "0" * 64})
    (tmp_path / "test.se1").write_bytes(b"wrong")
    with pytest.raises(RuntimeError, match="checksum mismatch"):
        E._verify_ephe_files(str(tmp_path))
    (tmp_path / "test.se1").unlink()
    with pytest.raises(RuntimeError, match="required file missing"):
        E._verify_ephe_files(str(tmp_path))


@pytest.mark.parametrize("module", ["calendar_2026", "forward_daybyday"])
def test_report_ephemeris_alias_and_working_directory(module, tmp_path):
    script = """
import importlib.util, sys, html
from pathlib import Path
p = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("report_under_test", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
from finastro import ephem
assert m.EPHE is ephem
assert m.E is html.escape
assert m.EPHE.init() == "swisseph_files"
"""
    subprocess.check_call([sys.executable, "-c", script, str(ROOT / "tools" / (module + ".py"))], cwd=tmp_path)
