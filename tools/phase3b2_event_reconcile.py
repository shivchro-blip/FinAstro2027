"""Phase 3B.2 Workstream B: one-to-one reconciliation of two full market-event exports.

Read-only. Replaces the overlap-graph components of the earlier structural
comparison (8,299 many-to-many components) with a deterministic one-to-one
assignment per rule: exact (start, end) matches first, then nearest
(|d start| + |d end|) pairs that overlap or lie within 60 s, within 3 days.
Whatever remains on either side is listed with its duration and, optionally,
checked against independent single-body sign/nakshatra roots.

  python tools/phase3b2_event_reconcile.py --base base.json.gz --cand cand.json.gz \
      --out out.json [--ingress ephe] [--max-check 400]
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import importlib.util
import json
import pathlib

_spec = importlib.util.spec_from_file_location(
    "mcc", pathlib.Path(__file__).with_name("phase3b2_metal_capture_compare.py"))
mcc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mcc)

KEEP = ("rule_id", "tone", "start", "end")


def load(p):
    raw = pathlib.Path(p).read_bytes()
    data = json.loads(gzip.decompress(raw) if p.endswith(".gz") else raw)
    return data, hashlib.sha256(raw).hexdigest(), hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def dur(e):
    if not e.get("end"):
        return None
    return (mcc.ts(e["end"]) - mcc.ts(e["start"])).total_seconds()


def reconcile(B, C):
    pairs, ob, oc = mcc.pair_sweep(B, C)
    kinds = collections.Counter(k for *_, k in pairs)
    hs, he, tone = collections.Counter(), collections.Counter(), collections.Counter()
    moves = []
    for i, j, _ in pairs:
        ds = (mcc.ts(C[j]["start"]) - mcc.ts(B[i]["start"])).total_seconds()
        de = (mcc.ts(mcc._end(C[j])) - mcc.ts(mcc._end(B[i]))).total_seconds()
        hs[mcc._bucket(ds)] += 1
        he[mcc._bucket(de)] += 1
        if B[i].get("tone") != C[j].get("tone"):
            tone[(B[i].get("tone"), C[j].get("tone"))] += 1
        if abs(ds) > 60 or abs(de) > 60:
            moves.append(dict(rule_id=B[i]["rule_id"], base=[B[i]["start"], B[i].get("end")],
                              cand=[C[j]["start"], C[j].get("end")], start_shift_s=ds, end_shift_s=de))

    def side(rows, idx):
        out = [dict({k: rows[i].get(k) for k in KEEP}, duration_s=dur(rows[i])) for i in idx]
        return sorted(out, key=lambda r: (r["rule_id"], r["start"]))

    only_b, only_c = side(B, ob), side(C, oc)

    def dhist(rows):
        h = collections.Counter()
        for r in rows:
            d = r["duration_s"]
            h["point" if d is None else "<=1h" if d <= 3600 else "<=1d" if d <= 86400 else ">1d"] += 1
        return dict(h)

    return {
        "events": [len(B), len(C)],
        "pairs": dict(kinds), "paired": len(pairs),
        "start_shift_hist": dict(hs), "end_shift_hist": dict(he),
        "tone_changes_in_pairs": {f"{a}->{b}": n for (a, b), n in tone.items()},
        "only_base_n": len(only_b), "only_cand_n": len(only_c),
        "only_base_duration": dhist(only_b), "only_cand_duration": dhist(only_c),
        "only_base_by_rule": dict(collections.Counter(r["rule_id"] for r in only_b).most_common()),
        "only_cand_by_rule": dict(collections.Counter(r["rule_id"] for r in only_c).most_common()),
        "only_cand_by_tone": dict(collections.Counter(r["tone"] for r in only_c)),
        "only_base_by_tone": dict(collections.Counter(r["tone"] for r in only_b)),
        "large_moves_n": len(moves),
        "large_moves": moves,
        "only_base": only_b, "only_cand": only_c,
    }


def check(ephe, rows, limit):
    """Nearest single-body sign/nakshatra root for each end of short leftover windows."""
    out = []
    for kind, r in rows[:limit]:
        if r.get("end") is None or r["duration_s"] is None or r["duration_s"] > 6 * 3600:
            continue
        t0 = mcc.ts(r["start"]) - mcc.dt.timedelta(minutes=20)
        t1 = mcc.ts(r["end"]) + mcc.dt.timedelta(minutes=20)
        roots = mcc.ingress_roots(ephe, t0, t1)
        s, e = mcc.nearest(roots, r["start"]), mcc.nearest(roots, r["end"])
        out.append(dict(set=kind, rule_id=r["rule_id"], start=r["start"], end=r["end"],
                        start_root_offset_s=s and s["offset_s"], end_root_offset_s=e and e["offset_s"],
                        start_root=s and f'{s["body"]} {s["kind"]}', end_root=e and f'{e["body"]} {e["kind"]}'))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--cand", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ingress")
    ap.add_argument("--max-check", type=int, default=400)
    a = ap.parse_args()
    (B, hb, cb), (C, hc, cc) = load(a.base), load(a.cand)
    res = reconcile(B, C)
    res["input_sha256"] = {"base_file": hb, "cand_file": hc, "base_content": cb, "cand_content": cc}
    if a.ingress:
        rows = [("only_cand", r) for r in res["only_cand"] if (r["duration_s"] or 1e9) <= 6 * 3600]
        rows += [("only_base", r) for r in res["only_base"] if (r["duration_s"] or 1e9) <= 6 * 3600]
        res["ingress_checks"] = check(a.ingress, rows, a.max_check)
        oks = [c for c in res["ingress_checks"]
               if c["start_root_offset_s"] is not None and abs(c["start_root_offset_s"]) <= 1
               and c["end_root_offset_s"] is not None and abs(c["end_root_offset_s"]) <= 1]
        res["ingress_summary"] = dict(checked=len(res["ingress_checks"]), both_ends_within_1s_of_root=len(oks))
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True, default=str))
    print(json.dumps({k: res[k] for k in ("events", "pairs", "start_shift_hist", "end_shift_hist",
                                          "tone_changes_in_pairs", "only_base_n", "only_cand_n",
                                          "only_base_duration", "only_cand_duration", "large_moves_n")},
                     indent=1))
    if "ingress_summary" in res:
        print(res["ingress_summary"])


if __name__ == "__main__":
    main()
