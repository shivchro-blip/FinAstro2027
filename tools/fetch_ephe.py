"""Fetch the Swiss Ephemeris data files the production build runs on.

    python tools/fetch_ephe.py

Writes `ephe/sepl_18.se1` (planets), `ephe/semo_18.se1` (Moon) and
`ephe/seas_18.se1` (main asteroids) -- the 1800-2399 CE files, which cover the
whole 2026 and 2027 spans. `ephe/` is gitignored: these are third-party data,
not project source. `finastro/ephem.py` picks the directory up automatically
(SE_EPHE_PATH, if set, wins), and every record's `qa.ephemeris` and the file's
`meta.ephemeris_backend` say which backend actually ran.

Each file is pinned by sha256, so a corrupted or substituted download fails
loudly instead of silently changing every minute in the calendar.
"""
from __future__ import annotations

import hashlib
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEST = ROOT / "ephe"
BASE = "https://raw.githubusercontent.com/aloistr/swisseph/cae9ecd4b201544d85e411aced17660932514d43/ephe/"

# Shared with the production calculation wrapper.
sys.path.insert(0, str(ROOT))
from finastro.ephe_manifest import EPHE_FILES as FILES  # noqa: E402



def _sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    DEST.mkdir(exist_ok=True)
    bad = 0
    for name, want in FILES.items():
        path = DEST / name
        if not (path.exists() and _sha(path) == want):
            with urllib.request.urlopen(BASE + name, timeout=60) as r:
                path.write_bytes(r.read())
        got = _sha(path)
        ok = got == want
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {name}  {got}")
        if not ok:
            path.unlink()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
