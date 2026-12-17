"""Phase 3B.2 Workstreams H/I: compare two full-refresh output trees.

Read-only. For every tracked file that differs between a baseline tree and a
candidate tree after each ran its own ``tools/refresh_all.py``, classify it as
identical bytes, identical after removing volatile fields (generation clocks,
ICS DTSTAMP, frozen_at stamps), or a content change. For the frozen monthly call
files, report day-level signal changes per market. Nothing in either tree is modified.

  python tools/phase3b2_output_compare.py --base TREE --cand TREE --files LIST --out out.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re

VOLATILE_KEYS = re.compile(r"(generated|generated_at|generated_utc|frozen_at|built|built_at|timestamp|created|created_at|run_at|as_of_utc|^made|^now)$", re.I)
VOLATILE_TEXT = [
    re.compile(r"^DTSTAMP:.*$", re.M),
    re.compile(r"(Generated|generated|Built|built|Updated|updated)( on| at)?:? \d{4}-\d\d-\d\d[ T]\d\d:\d\d(:\d\d)?( ?(UTC|ET|EST|EDT|Z))?"),
    re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d ET \(generated\)"),
]


def strip_json(x):
    if isinstance(x, dict):
        return {k: strip_json(v) for k, v in x.items() if not VOLATILE_KEYS.search(str(k))}
    if isinstance(x, list):
        return [strip_json(v) for v in x]
    return x


def normal(path, data):
    if path.endswith(".json"):
        try:
            return json.dumps(strip_json(json.loads(data)), sort_keys=True).encode()
        except ValueError:
            pass
    text = data.decode("utf-8", "replace")
    for rx in VOLATILE_TEXT:
        text = rx.sub("<volatile>", text)
    return text.encode()


def calls_diff(b, c):
    """Day-level difference of two frozen-call files: signal/strength per market, then any other field."""
    bd = {d["date"]: d for d in b.get("days", [])}
    cd = {d["date"]: d for d in c.get("days", [])}
    sig_rows, other = [], 0
    for day in sorted(set(bd) | set(cd)):
        x, y = bd.get(day, {}), cd.get(day, {})
        for mk in sorted(set(x.get("signals", {})) | set(y.get("signals", {}))):
            sx = [(s.get("sig"), s.get("st")) for s in x.get("signals", {}).get(mk, [])]
            sy = [(s.get("sig"), s.get("st")) for s in y.get("signals", {}).get(mk, [])]
            if sx != sy:
                sig_rows.append(dict(date=day, market=mk, base=sx, cand=sy))
        if strip_json(x) != strip_json(y):
            other += 1
    return dict(days_base=len(bd), days_cand=len(cd), sessions_base=b.get("sessions"),
                sessions_cand=c.get("sessions"), signal_changes=len(sig_rows),
                days_with_any_change=other, rows=sig_rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--cand", required=True)
    ap.add_argument("--files", required=True, help="file with one tracked path per line")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    B, C = pathlib.Path(a.base), pathlib.Path(a.cand)
    res = {"identical": [], "volatile_only": [], "content": [], "missing": [], "calls": {}}
    for f in sorted({x.strip() for x in open(a.files) if x.strip()}):
        pb, pc = B / f, C / f
        if not pb.exists() or not pc.exists():
            res["missing"].append(f)
            continue
        db, dc = pb.read_bytes(), pc.read_bytes()
        if db == dc:
            res["identical"].append(f)
        elif normal(f, db) == normal(f, dc):
            res["volatile_only"].append(f)
        else:
            res["content"].append(dict(path=f, base_sha256=hashlib.sha256(db).hexdigest(),
                                       cand_sha256=hashlib.sha256(dc).hexdigest(),
                                       base_bytes=len(db), cand_bytes=len(dc)))
        if f.endswith("_calls_ET.json"):
            res["calls"][f] = calls_diff(json.loads(db), json.loads(dc))
    res["summary"] = {k: len(v) for k, v in res.items() if isinstance(v, list)}
    res["calls_summary"] = {k: {x: v[x] for x in ("signal_changes", "days_with_any_change")} for k, v in res["calls"].items()}
    json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps({"summary": res["summary"], "calls": res["calls_summary"]}, indent=1))


if __name__ == "__main__":
    main()
