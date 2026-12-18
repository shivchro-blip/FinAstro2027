"""Prove input and cache mutations invalidate deterministic provenance."""
import json
from pathlib import Path

import pytest

from finastro import cache_identity as C


def test_cache_identity_rejects_missing_or_changed_inputs(tmp_path):
    (tmp_path/"source.py").write_text("alpha",encoding="utf-8")
    cache=tmp_path/"events.json.gz"
    cache.write_bytes(b"deterministic content")
    paths=("source.py",)
    assert not C.compatible(cache,tmp_path,paths)[0]
    C.write_manifest(cache,tmp_path,paths)
    assert C.compatible(cache,tmp_path,paths)==(True,"verified")
    original=json.loads(C.manifest_path(cache).read_text())
    assert original["cache_sha256"]==C.sha(cache)
    (tmp_path/"source.py").write_text("beta",encoding="utf-8")
    assert not C.compatible(cache,tmp_path,paths)[0]
    (tmp_path/"source.py").write_text("alpha",encoding="utf-8")
    assert C.compatible(cache,tmp_path,paths)[0]
    cache.write_bytes(b"corrupted content")
    assert not C.compatible(cache,tmp_path,paths)[0]
    with pytest.raises(RuntimeError,match="Unverifiable"):
        C.require_compatible(cache,tmp_path,paths)


def test_cache_identity_rejects_a_different_swiss_library(tmp_path, monkeypatch):
    """Closure audit: the sidecar hashed requirements.txt (a version floor) but not the installed
    pyswisseph, so a cache built by another library version still verified."""
    import swisseph
    (tmp_path/"source.py").write_text("alpha",encoding="utf-8")
    cache=tmp_path/"events.json.gz"
    cache.write_bytes(b"deterministic content")
    paths=("source.py",)
    C.write_manifest(cache,tmp_path,paths)
    assert C.compatible(cache,tmp_path,paths)[0]
    monkeypatch.setattr(swisseph, "version", swisseph.version + "-other")
    assert not C.compatible(cache,tmp_path,paths)[0]


def test_missing_astro_input_is_explicit(tmp_path):
    (tmp_path/"events.gz").write_bytes(b"foo")
    with pytest.raises(FileNotFoundError,match="Required cache input"):
        C.source_signature(tmp_path,("build/astronomy_2027.json",))


def test_deterministic_cache_and_interrupted_publication(tmp_path, monkeypatch):
    (tmp_path/"source").write_text("fixed")
    paths=("source",)
    cache=tmp_path/"cache.gz"
    C.write_json_cache(cache, {"b":2,"a":1}, tmp_path, paths)
    first=cache.read_bytes()
    C.write_json_cache(cache, {"a":1,"b":2}, tmp_path, paths)
    assert cache.read_bytes()==first
    assert C.compatible(cache,tmp_path,paths)[0]
    with monkeypatch.context() as m:
        def fail(*args):
            raise OSError("interrupted")
        m.setattr(C, "write_manifest", fail)
        with pytest.raises(OSError,match="interrupted"):
            C.write_json_cache(cache, {"a":3}, tmp_path, paths)
    assert not C.compatible(cache,tmp_path,paths)[0]
    C.write_json_cache(cache, {"a":3}, tmp_path, paths)
    assert C.compatible(cache,tmp_path,paths)[0]


def test_staging_missing_prerequisites(tmp_path):
    from tools.phase3b2_prerequisites import verify
    with pytest.raises(RuntimeError, match="Missing historical prerequisites:.*market_events"):
        verify(tmp_path, "candidate")


def test_calendar_verdict_cache_is_reused_only_with_matching_provenance(tmp_path, monkeypatch):
    """Closure audit: calendar_verdicts/<year>.json.gz was reused whenever the file existed, so a
    cache built before a rule change was scored silently. It now needs a matching sidecar."""
    import importlib.util, swisseph
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("crb_cache_test", root / "tools" / "calendar_rules_backtest.py")
    CRB = importlib.util.module_from_spec(spec); spec.loader.exec_module(CRB)
    monkeypatch.setattr(CRB, "CACHE", tmp_path)
    year = 2026
    legacy = tmp_path / f"{year}.json.gz"
    import gzip
    with gzip.open(legacy, "wt", encoding="utf-8") as f:
        json.dump([{"rule_id": "stale"}], f)
    assert not CRB.cache_valid(year)[0]                          # legacy file, no sidecar
    C.write_json_cache(legacy, [{"rule_id": "fresh"}], root, CRB.cache_inputs(year))
    assert CRB.cache_valid(year) == (True, "verified")
    assert f"build/astronomy_{year}.json" in CRB.cache_inputs(year) and "finastro/verdicts.py" in CRB.cache_inputs(year)
    monkeypatch.setattr(swisseph, "version", swisseph.version + "-other")
    assert not CRB.cache_valid(year)[0]                          # another Swiss library
    monkeypatch.undo(); monkeypatch.setattr(CRB, "CACHE", tmp_path)
    legacy.write_bytes(legacy.read_bytes()[:-3])                 # damaged cache
    assert not CRB.cache_valid(year)[0]
