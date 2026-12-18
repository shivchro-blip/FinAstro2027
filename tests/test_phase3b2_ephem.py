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


def test_relative_ephemeris_path_still_checked_after_cwd_change(monkeypatch, tmp_path):
    """The fast re-entry path must not hide a relative value that now resolves elsewhere."""
    E.init()
    key = E.CONF["ephemeris"]["se_ephe_path_env"]
    configured = Path(E._CONFIGURED_PATH)
    monkeypatch.chdir(configured.parent)
    monkeypatch.setenv(key, configured.name)          # same directory, relative spelling
    assert E.init() == "swisseph_files"
    monkeypatch.chdir(tmp_path)                       # same raw value, different meaning
    with pytest.raises(RuntimeError, match="path changed"):
        E.init()


def test_sampling_fast_path_preserves_windows():
    """Partitioning reuses boundary-key values between steps; outputs must be unchanged."""
    from finastro.pdfref import engine
    t0 = dt.datetime(2015, 11, 2, 20, tzinfo=dt.timezone(dt.timedelta(hours=-5)))
    grid = engine.Grid(t0, t0 + dt.timedelta(hours=3))
    def venus_mars(s):
        return s["Venus"].sign_i == s["Mars"].sign_i
    venus_mars.boundaries = [lambda s: s["Venus"].sign_i, lambda s: s["Mars"].sign_i]
    w = engine.value_windows(grid, venus_mars)
    # Venus entered Virgo 21:01:04.3 ET and Mars 21:38:04.9 ET (independent Swiss roots):
    # one hour step holds a reversible false gap that equal endpoints would hide.
    vals = [x.value for x in w]
    assert vals == [True, False, True]
    assert w[1].start.astimezone(t0.tzinfo).strftime("%H:%M:%S") == "21:01:05"
    assert w[1].end.astimezone(t0.tzinfo).strftime("%H:%M:%S") == "21:38:05"


def test_pre_1800_reference_charts_use_explicit_audited_moshier():
    """NYSE 1792 is before the pinned files: implicit fallback fails, the explicit route is audited."""
    import pytest
    import swisseph as swe
    from finastro import ephem as E
    jd = 2375712.129166667  # NYSE natal chart, 17 May 1792
    fl = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL
    with pytest.raises(RuntimeError, match="fallback"):
        E.calc_ut_checked(jd, swe.SUN, fl)
    before = E.MOSHIER_EXPLICIT_CALLS
    vals, returned = E.calc_ut_before_pinned_files(jd, swe.SUN, fl)
    assert returned & swe.FLG_MOSEPH and not returned & swe.FLG_SWIEPH
    assert E.MOSHIER_EXPLICIT_CALLS == before + 1
    ref, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_MOSEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL)
    assert vals[0] == ref[0]
    with pytest.raises(RuntimeError, match="covered by the pinned"):
        E.calc_ut_before_pinned_files(E.PINNED_FILE_START_JD, swe.SUN, fl)
    # the first date the explicit interface refuses is served by the Swiss files
    assert E.calc_ut_checked(E.PINNED_FILE_START_JD, swe.SUN, fl)[1] & swe.FLG_SWIEPH


def test_calc_ut_auto_routes_by_pinned_coverage():
    """Tool drop-in: Swiss files from 1800, explicit Moshier before, nodes always checked."""
    import swisseph as swe
    from finastro import ephem as E
    fl = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL
    assert E.calc_ut_auto(2461400.5, swe.MARS, fl)[1] & swe.FLG_SWIEPH          # Dec 2026
    old = E.calc_ut_auto(2369916.4243, swe.MOON, fl)                           # USA 1776
    assert old[1] & swe.FLG_MOSEPH
    node = E.calc_ut_auto(2369916.4243, swe.MEAN_NODE, fl)
    assert node[1] & swe.FLG_SWIEPH
    assert node[0][0] == swe.calc_ut(2369916.4243, swe.MEAN_NODE, fl)[0][0]


def test_direct_tools_do_not_call_swisseph_unchecked():
    """No production tool may call swisseph.calc_ut directly (silent Moshier fallback)."""
    import pathlib
    import re
    root = pathlib.Path(__file__).resolve().parents[1]
    allowed = {"phase3b2_swe_audit_hook.py", "phase3b2_metal_capture_compare.py",
               "phase3b2_d9_roots.py", "phase3b2_kb2_roots.py",
               "phase3b2_detector_screen.py", "phase3b2_closure_screens.py"}  # independent checkers: own path, pinned hashes, flag checks
    offenders = [p.name for p in sorted((root / "tools").glob("*.py"))
                 if p.name not in allowed and re.search(r"\bswe\.calc_ut\(", p.read_text(encoding="utf-8"))]
    assert offenders == [], offenders
    # The package itself: only finastro/ephem.py (the checked wrappers) may call it.
    pkg = [str(p.relative_to(root)) for p in sorted((root / "finastro").rglob("*.py"))
           if p.name != "ephem.py" and re.search(r"\bswe\.calc_ut\(", p.read_text(encoding="utf-8"))]
    assert pkg == [], pkg


def test_shadbala_chart_refuses_a_swiss_path_changed_after_init():
    """Closure audit: build_chart used unchecked calc_ut, so a Swiss path changed in-process
    after ephem.init() returned Moshier positions silently. It must raise instead."""
    from finastro.pdfref import shadbala as SB
    E.init()
    try:
        swe.set_ephe_path("/nonexistent_finastro_ephe")
        with pytest.raises(RuntimeError, match="backend fallback"):
            SB.build_chart(dt.datetime(2027, 1, 4, 12, tzinfo=dt.timezone.utc), 40.7, -74.0)
    finally:
        swe.set_ephe_path(E._CONFIGURED_PATH)
    _, returned = swe.calc_ut(swe.julday(2027, 1, 4, 12), swe.SUN, swe.FLG_SWIEPH)
    assert returned & swe.FLG_SWIEPH


def test_shadbala_raman_chart_does_not_leak_its_ayanamsa():
    """build_chart(ayanamsa=Raman) for the book's worked example must not leave the
    process in Raman mode for later Lahiri calculations."""
    from finastro.pdfref import shadbala as SB
    jd = swe.julday(2027, 1, 4, 12)
    E.init()
    lahiri = swe.get_ayanamsa_ut(jd)
    SB.build_chart(dt.datetime(1918, 10, 16, 8, 52, 16, tzinfo=dt.timezone.utc), 13.0, 77 + 35 / 60,
                   ayanamsa=swe.SIDM_RAMAN)
    assert swe.get_ayanamsa_ut(jd) == lahiri
