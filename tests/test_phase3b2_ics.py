"""Fast-trigger UIDs must be stable across independent processes."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = """
import sys
sys.path.insert(0, "tools")
import fast_trigger_analysis as f
print(f.fast_uid("gold", "2027-01-20", "Saturn Moon window"))
print(f.fast_uid("silver", "2027-01-20", "Saturn Moon window"))
"""

def test_fast_uid_across_hash_seeds():
    results = []
    for seed in ("0", "1", "137"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        results.append(subprocess.check_output([sys.executable, "-c", SCRIPT],
                                               cwd=ROOT, env=env, text=True))
    assert len(set(results)) == 1
    gold, silver = results[0].strip().splitlines()
    assert gold != silver
    assert gold.startswith("fast-gold-2027-01-20-")

def test_watch_item_change_changes_identity():
    sys.path.insert(0, str(ROOT / "tools"))
    import fast_trigger_analysis as f
    a = f.fast_uid("gold", "2027-01-20", "Saturn Moon window")
    assert a == f.fast_uid("gold", "2027-01-20", "Saturn Moon window")
    assert a != f.fast_uid("gold", "2027-01-20", "Venus window")
    assert a != f.fast_uid("gold", "2027-01-21", "Saturn Moon window")
