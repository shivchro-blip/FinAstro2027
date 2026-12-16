"""Capture actual generated datasets; never infer generation provenance."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

def capture(root, output):
    root=Path(root); output=Path(output); output.mkdir(parents=True,exist_ok=True)
    paths=[root/"build/pdfref/backtest/market_events_2000-2026.json.gz",
           root/"build/pdfref/calendar_2027_NY_master.json",
           root/"build/pdfref/calendar_2027_NY_moon_layer.json"]
    paths+=sorted((root/"build/pdfref/backtest").glob("market_events*manifest*"))
    paths+=sorted((root/"ephe").glob("*.se1"))
    rows={}
    for p in paths:
        if not p.is_file(): raise FileNotFoundError(p)
        rows[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
        if p.suffix!=".se1": shutil.copy2(p,output/p.name)
    (output/"capture.json").write_text(json.dumps({"revision":subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip(),"sha256":rows,"backend":"not observed in generator; requires runtime instrumentation"},indent=2))
if __name__=="__main__":
    import sys
    capture(Path.cwd(),sys.argv[1])
