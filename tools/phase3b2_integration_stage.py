"""Isolated integration smoke partitions; never publish; retrospective fitting is confined to disposable staging."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
PARTITIONS={
    "calendar": [["tools/build_pdf_calendar.py"], ["tools/calendar_2026.py"]],
    "fast": [["tools/fast_trigger_analysis.py","2026-11-22","2027-12-31"],["tools/fast_trigger_analysis.py","2026-11-22","2027-12-31","--metal","silver"]],
    "exports": [["gold_trading/export_signals.py"]],
    "regression": [["-m","pytest","-q","tests/"]],
}
def inventory():
    paths=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0")
    return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths if p and (ROOT/p).is_file() and (p.endswith((".ics",".json",".gz",".csv",".html",".pdf")) or "AURUM_COMMIT" in p)}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("partition",choices=PARTITIONS)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("FINASTRO_ISOLATED_STAGE")!="1":
        raise SystemExit("Requires isolated CI checkout")
    a.output.mkdir(parents=True,exist_ok=True)
    before=inventory()
    (a.output/"before.json").write_text(json.dumps(before,sort_keys=True,indent=2))
    rows=[]
    for i,cmd in enumerate(PARTITIONS[a.partition]):
        start=time.monotonic()
        with (a.output/f"step-{i}.log").open("w") as log:
            r=subprocess.run(["/usr/bin/time","-v",sys.executable,*cmd],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        rows.append(dict(command=cmd,returncode=r.returncode,seconds=time.monotonic()-start))
        (a.output/"steps.json").write_text(json.dumps(rows,indent=2))
        if r.returncode:
            print((a.output/f"step-{i}.log").read_text()[-12000:], flush=True)
            break
    after=inventory()
    (a.output/"after.json").write_text(json.dumps(after,sort_keys=True,indent=2))
    changed=[k for k in sorted(before.keys()|after.keys()) if before.get(k)!=after.get(k)]
    frozen=[k for k in changed if "_calls_ET.json" in k or "archive" in k.lower() or "AURUM_COMMIT" in k]
    (a.output/"comparison.json").write_text(json.dumps(dict(changed=changed,protected_changed=frozen,cache_bytes=sum(x.stat().st_size for x in (ROOT/"build").rglob("*.gz"))),indent=2))
    return int(bool(frozen or any(x["returncode"] for x in rows)))
if __name__=="__main__":
    raise SystemExit(main())
