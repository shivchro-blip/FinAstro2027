"""Versioned, fail-closed provenance for generated market event caches.

Avoids trusting file modification time alone. Does not modify frozen archives.
"""
from __future__ import annotations
import hashlib
import gzip
import os
import tempfile
import json
from pathlib import Path

SCHEMA="scientific-cache-v3"  # v3: the installed Swiss Ephemeris library version is part of the identity
SOURCES=(
    "config/conventions.yaml",
    "finastro/ephe_manifest.py",
    "finastro/cache_identity.py",
    "requirements.txt",
    "finastro/ephem.py",
    "finastro/sky.py",
    "finastro/pdfref/engine.py",
    "finastro/pdfref/catalogue.py",
    "finastro/pdfref/detect.py",
    "finastro/pdfref/user_rules.py",
    "tools/market_events.py",
    "tools/backtest_gold.py",
    "tools/build_metal_report.py",
)


def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def backend_identity() -> dict:
    """The calculation library actually installed. requirements.txt only sets a floor
    (pyswisseph>=...), so its bytes do not identify the backend that built a cache."""
    import swisseph
    return {"swisseph": swisseph.version}


def source_signature(root: Path, paths=None) -> dict:
    """Digest every upstream generator and astronomy layer by actual bytes."""
    root=Path(root)
    if paths is None:
        paths=(*SOURCES, *(f"build/astronomy_{y}.json" for y in range(1999,2028)))
    hashes={}
    for relative in sorted(paths):
        f=root/relative
        if not f.is_file():
            raise FileNotFoundError(f"Required cache input missing: {relative}; regenerate astronomy first")
        hashes[relative]=sha(f)
    backend=backend_identity()
    encoded=json.dumps({"schema":SCHEMA,"backend":backend,"inputs":hashes},sort_keys=True,separators=(",",":"))
    return {"schema":SCHEMA,"backend":backend,"input_digest":hashlib.sha256(encoded.encode()).hexdigest(),"inputs":hashes}


def manifest_for(cache_file: Path, root: Path, paths=None) -> dict:
    obj=source_signature(root,paths)
    obj["cache_sha256"]=sha(cache_file)
    return obj


def manifest_path(cache_file: Path) -> Path:
    return cache_file.with_suffix(cache_file.suffix+".meta.json")


def write_manifest(cache_file: Path, root: Path, paths=None):
    meta=manifest_for(cache_file,root,paths)
    path=manifest_path(cache_file)
    atomic_bytes(path, (json.dumps(meta,sort_keys=True,indent=2)+"\n").encode("utf-8"))


def compatible(cache_file: Path, root: Path, paths=None) -> tuple[bool,str]:
    if not cache_file.is_file():
        return False, "cache file missing"
    path=manifest_path(cache_file)
    if not path.is_file():
        return False, "scientific provenance sidecar missing (legacy cache requires rebuild)"
    try:
        recorded=json.loads(path.read_text(encoding="utf-8"))
        expected=manifest_for(cache_file,root,paths)
    except (OSError,ValueError,TypeError) as exc:
        return False, f"cache provenance error: {exc}"
    if recorded != expected:
        return False, "source, astronomical data or cache content changed; rebuild"
    return True, "verified"


def require_compatible(cache_file: Path, root: Path, paths=None):
    valid,why=compatible(cache_file,root,paths)
    if not valid:
        raise RuntimeError(f"Unverifiable market event cache: {why}")


def atomic_bytes(path: Path, data: bytes):
    """Unique temporary file; interrupted writes never replace the destination."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=path.name+".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def write_json_cache(path: Path, payload, root: Path, paths):
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    atomic_bytes(path, gzip.compress(data, mtime=0))
    write_manifest(path, root, paths)
