"""Read-only ICS inventory; never rewrite a published calendar."""
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def inventory(root):
    archives = []
    exporters = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(x in {".git", ".venv", "__pycache__"} for x in path.relative_to(root).parts):
            continue
        if path.suffix == ".ics":
            raw = path.read_bytes()
            lines = raw.decode("utf-8-sig").splitlines()
            uids = [x[4:] for x in lines if x.startswith("UID:")]
            archives.append(dict(path=str(path.relative_to(root)), sha256=hashlib.sha256(raw).hexdigest(),
                events=lines.count("BEGIN:VEVENT"), uids=len(uids),
                duplicate_uids=sorted(k for k,v in collections.Counter(uids).items() if v>1)))
        elif path.suffix == ".py" and path.name != Path(__file__).name:
            source = path.read_text(encoding="utf-8")
            if "BEGIN:VCALENDAR" in source or "UID:" in source:
                exporters.append(dict(path=str(path.relative_to(root)), uid_lines=[
                    dict(line=i, source=s.strip()) for i,s in enumerate(source.splitlines(),1)
                    if "UID:" in s or "hash(" in s or "def unique_uids" in s]))
    return dict(archives=archives, exporters=exporters)

if __name__ == "__main__":
    print(json.dumps(inventory(ROOT), indent=2, sort_keys=True))
