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


def test_missing_astro_input_is_explicit(tmp_path):
    (tmp_path/"events.gz").write_bytes(b"foo")
    with pytest.raises(FileNotFoundError,match="Required cache input"):
        C.source_signature(tmp_path,("build/astronomy_2027.json",))
