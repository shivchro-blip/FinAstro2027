"""Re-evaluate Phase 3B's 500 recorded midpoint discrepancies against detectors.

This is a *replay* of a fixed audit inventory, not independent discovery of every
possible transition. It writes a row for every known probe, including failures.
Usage: python tools/phase3b2_midpoint_audit.py --output evidence/boundary
"""
from __future__ import annotations

import argparse
import ast
import csv
import datetime as dt
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from finastro.pdfref import catalogue
from finastro.pdfref.engine import Grid, snapshot

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "phase3b_boundary_screen.csv"
FIELDS = ["id", "hour_utc", "from_utc", "until_utc", "kind",
          "source_midpoint_value", "direct_midpoint_value", "detected_values",
          "source_matches_direct", "detector_matches_direct", "classification"]


def normalize(value):
    if value is False or value is None:
        return "False"
    return str(value)


def evaluate(row, rules):
    start = dt.datetime.fromisoformat(row["hour_utc"])
    end = start + dt.timedelta(hours=1)
    midpoint = dt.datetime.fromisoformat(row["from_utc"]) + (
        dt.datetime.fromisoformat(row["until_utc"]) -
        dt.datetime.fromisoformat(row["from_utc"])) / 2
    rule = rules[row["id"]]
    closure = dict(zip(rule.detector.__code__.co_freevars,
                       (x.cell_contents for x in rule.detector.__closure__ or ())))
    predicate = closure.get("pred")
    if predicate is None:
        raise ValueError(f"not a windows factory: {row['id']}")
    direct = normalize(predicate(snapshot(midpoint)))
    hits = rule.detector(SimpleNamespace(grid=Grid(start, end)))
    observed = [normalize(hit.facts.get("value", True))
                for hit in hits if hit.start <= midpoint and
                (hit.end is None or midpoint < hit.end)]
    source = row["midpoint_value"]
    expected_active = direct != "False"
    detector_ok = bool(observed) == expected_active and (
        not expected_active or direct in observed or direct == "True")
    source_ok = direct == source
    return dict(id=row["id"], hour_utc=row["hour_utc"],
                from_utc=row["from_utc"], until_utc=row["until_utc"],
                kind=row["kind"], source_midpoint_value=source,
                direct_midpoint_value=direct, detected_values=repr(observed),
                source_matches_direct=source_ok, detector_matches_direct=detector_ok,
                classification=("RESOLVED" if source_ok and detector_ok else
                                "SOURCE_MISMATCH" if not source_ok else "DETECTOR_MISMATCH"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=Path("evidence/boundary"))
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rules = {r.id: r for r in catalogue.RULES}
    source = list(csv.DictReader(SOURCE.open(encoding="utf-8")))
    results = []
    for row in source:
        try:
            results.append(evaluate(row, rules))
        except Exception as exc:
            results.append(dict(id=row["id"], hour_utc=row["hour_utc"],
                                from_utc=row["from_utc"], until_utc=row["until_utc"],
                                kind=row["kind"], source_midpoint_value=row["midpoint_value"],
                                direct_midpoint_value="", detected_values="",
                                source_matches_direct=False, detector_matches_direct=False,
                                classification=f"ERROR: {type(exc).__name__}: {exc}"))
    with (args.output / "midpoint_replay.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(x["classification"] for x in results)
    summary = {"source_rows": len(source), "classifications": dict(counts),
               "rule_ids": len({r["id"] for r in source}),
               "verified_detector_matches": sum(x["detector_matches_direct"] is True for x in results)}
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, sort_keys=True))
    return 0 if len(source) == 500 and counts.get("RESOLVED", 0) == 500 else 1


if __name__ == "__main__":
    raise SystemExit(main())
