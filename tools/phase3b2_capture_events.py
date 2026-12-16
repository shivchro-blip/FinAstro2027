"""Capture only explicitly generated datasets with source and input hashes."""
import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

DATASETS={"historical":"build/pdfref/backtest/market_events_2000-2026.json.gz",
          "major":"build/pdfref/calendar_2027_NY_master.json",
          "moon":"build/pdfref/calendar_2027_NY_moon_layer.json"}
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def capture(root, output, family):
    root=Path(root); output=Path(output); output.mkdir(parents=True,exist_ok=True)
    names=["historical"] if family=="historical" else ["major","moon"]
    rows={}
    for name in names:
        p=root/DATASETS[name]
        raw=p.read_bytes()
        data=json.loads(gzip.decompress(raw) if p.suffix==".gz" else raw)
        records=data if name=="historical" else data["events"]
        if not isinstance(records,list) or not records: raise ValueError("Invalid dataset "+name)
        dest=output/(name+".json.gz")
        dest.write_bytes(raw if p.suffix==".gz" else gzip.compress(raw,mtime=0))
        rows[name]={"source":DATASETS[name],"records":len(records),"source_sha256":sha(p),"artifact_sha256":sha(dest)}
        side=p.with_suffix(p.suffix+".meta.json")
        if side.exists(): shutil.copy2(side,output/(name+".meta.json"))
        rows[name]["cache_manifest_sha256"]=sha(side) if side.exists() else None
    inputs={}
    for pattern in ("ephe/*.se1","build/astronomy_*.json","build/calendar_2027.json","config/conventions.yaml","requirements.txt","finastro/**/*.py","tools/*.py"):
        for p in sorted(root.glob(pattern)):
            if p.is_file(): inputs[str(p.relative_to(root))]=sha(p)
    (output/"capture.json").write_text(json.dumps({"revision":subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip(),"datasets":rows,"inputs":inputs,"backend":"unverified in generator","calculation_flags":"unverified in generator","generation_command":"python tools/market_events.py" if family=="historical" else "python tools/build_pdf_calendar.py"},indent=2,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("output"); p.add_argument("family",choices=["historical","calendar"]); a=p.parse_args()
    capture(Path.cwd(),a.output,a.family)
