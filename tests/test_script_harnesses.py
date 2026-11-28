"""Run the two script-style harnesses (see conftest.py) under pytest, so `pytest tests/` covers them."""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("script", ["test_rule_layer.py", "test_2027_astronomy.py"])
def test_harness_passes(script):
    r = subprocess.run([sys.executable, str(ROOT / "tests" / script)], cwd=ROOT, capture_output=True, text=True, timeout=1200)
    tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-500:]
    assert r.returncode == 0, f"{script} failed: {tail}"
    m = re.search(r"(\d+)/(\d+) checks passed", r.stdout)
    assert m and m.group(1) == m.group(2), f"{script}: {tail}"
