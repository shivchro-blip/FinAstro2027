"""Phase 3B.2 Workstream E: fast-trigger ICS identity audit and migration mapping.

Read-only. Parses actually published fast-trigger ICS archives (recovered from
git history), a baseline regeneration and a candidate regeneration, then

1. reproduces the legacy identifier ``abs(hash(item)) % 10**6`` for every
   regenerated item in two fresh processes with different PYTHONHASHSEED values
   (legacy instability) and the candidate SHA-256 identifier likewise (stability),
   checking the candidate file's UIDs against the recomputed values;
2. builds an explicit continuity table from each archived published event to the
   candidate events keyed on (metal, DTSTART, item text). Nothing is published,
   cancelled or migrated here.

  python tools/phase3b2_ics_continuity.py --archive gold:72f32db:a.ics ... \
      --baseline gold:base_gold.ics --candidate gold:cand_gold.ics --out ics.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys

DESC = re.compile(r"^Window (\S+) to (\S+): (.*)\. Fast triggers tested inside windows")


def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text)


def unescape(v):
    return v.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")


def parse(path):
    events, cur = [], None
    for line in unfold(open(path, encoding="utf-8").read()).splitlines():
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT":
            events.append(cur)
            cur = None
        elif cur is not None and ":" in line:
            k, v = line.split(":", 1)
            cur[k.split(";")[0]] = unescape(v)
    for e in events:
        m = DESC.match(e.get("DESCRIPTION", ""))
        e["item"] = m.group(3) if m else None
        e["window"] = [m.group(1), m.group(2)] if m else None
    return events


LEGACY = "import sys,json;print(json.dumps([abs(hash(i)) % 10**6 for i in json.load(sys.stdin)]))"
CANDIDATE = ("import sys,json,hashlib;print(json.dumps([hashlib.sha256(i.encode('utf-8')).hexdigest()[:20]"
             " for i in json.load(sys.stdin)]))")


def run_seed(code, items, seed):
    env = {"PYTHONHASHSEED": str(seed), "PATH": "/usr/bin:/bin"}
    out = subprocess.run([sys.executable, "-I", "-c", code], input=json.dumps(items), text=True,
                         capture_output=True, env=env, check=True).stdout
    return json.loads(out)


def spec(s):
    metal, *rest = s.split(":")
    return metal, rest


def key(metal, e):
    return (metal, e.get("DTSTART"), e.get("item"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", nargs="*", default=[], help="metal:commit:path")
    ap.add_argument("--baseline", nargs="*", default=[], help="metal:path")
    ap.add_argument("--candidate", nargs="*", default=[], help="metal:path")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = {"archives": [], "baseline": {}, "candidate": {}, "continuity": []}
    arch = []
    for s in a.archive:
        metal, (commit, path) = spec(s)
        ev = parse(path)
        arch += [(metal, commit, e) for e in ev]
        res["archives"].append(dict(metal=metal, commit=commit, events=len(ev), unique_uids=len({e["UID"] for e in ev}),
                                    sha256=hashlib.sha256(open(path, "rb").read()).hexdigest()))
    for side in ("baseline", "candidate"):
        for s in getattr(a, side):
            metal, (path,) = spec(s)
            ev = parse(path)
            items = [e["item"] for e in ev]
            legacy = [run_seed(LEGACY, items, seed) for seed in (1, 137)]
            cand = [run_seed(CANDIDATE, items, seed) for seed in (1, 137)]
            file_suffix = [e["UID"].split("@")[0].rsplit("-", 1)[-1] for e in ev]
            res[side][metal] = dict(
                events=len(ev), unique_uids=len({e["UID"] for e in ev}),
                items_parsed=sum(i is not None for i in items),
                legacy_uids_changed_between_seeds=sum(x != y for x, y in zip(*legacy)),
                candidate_uids_changed_between_seeds=sum(x != y for x, y in zip(*cand)),
                file_uids_equal_candidate_formula=sum(f == c for f, c in zip(file_suffix, cand[0])),
                sha256=hashlib.sha256(open(path, "rb").read()).hexdigest())
    cand_events = {}
    for s in a.candidate:
        metal, (path,) = spec(s)
        for e in parse(path):
            cand_events.setdefault(key(metal, e), []).append(e)
    for metal, commit, e in arch:
        hits = cand_events.get(key(metal, e), [])
        res["continuity"].append(dict(
            metal=metal, archive_commit=commit, old_uid=e["UID"], dtstart=e.get("DTSTART"), item=e.get("item"),
            status="continuing" if len(hits) == 1 else "ambiguous" if hits else "retired_or_changed",
            new_uid=hits[0]["UID"] if len(hits) == 1 else None))
    seen = {key(m, e) for m, _, e in arch}
    res["candidate_only"] = sum(len(v) for k, v in cand_events.items() if k not in seen)
    res["continuity_summary"] = {s: sum(r["status"] == s for r in res["continuity"])
                                 for s in ("continuing", "ambiguous", "retired_or_changed")}
    json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "continuity"}, indent=1))


if __name__ == "__main__":
    main()
