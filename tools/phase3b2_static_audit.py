"""Read-only catalogue and direct Swiss Ephemeris usage inventory.

Produces machine-readable traceability, not proof of astronomical correctness.
Run with: python -m tools.phase3b2_static_audit --output evidence/static
"""
from __future__ import annotations

import argparse
import ast
import csv
import inspect
import json
from collections import Counter
from pathlib import Path

from finastro.pdfref import catalogue

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ("id", "markets", "source_refs", "detector", "factory",
           "primitive_count", "registered_primitives", "predicate_file",
           "audit_status")


def describe_rule(rule):
    detector = rule.detector
    code = getattr(detector, "__code__", None)
    free = dict(zip(code.co_freevars, (c.cell_contents for c in detector.__closure__ or ()))) if code else {}
    pred = free.get("pred")
    factory = getattr(detector, "__qualname__", type(detector).__name__)
    registered = getattr(pred, "boundaries", ()) if pred is not None else ()
    if pred is None:
        status = "BESPOKE_OR_UNMAPPED"
    elif registered:
        status = "REGISTERED_PRIMITIVES_NOT_YET_CERTIFIED"
    else:
        status = "UNREGISTERED_PREDICATE_REQUIRES_SCREEN"
    return dict(id=rule.id, markets=";".join(map(str,rule.markets)),
                source_refs=";".join(map(str,rule.refs)),
                detector=factory, factory="window_or_entry" if pred else "other",
                primitive_count=len(registered),
                registered_primitives=bool(registered),
                predicate_file=inspect.getsourcefile(pred) or "" if pred else "",
                audit_status=status)


def direct_calls():
    results=[]
    excluded={"build", ".git", ".venv", "__pycache__", "ephe", "site-packages"}
    for path in sorted(ROOT.rglob("*.py")):
        if any(p in excluded for p in path.relative_to(ROOT).parts):
            continue
        try:
            source=path.read_text(encoding="utf-8")
            tree=ast.parse(source,filename=str(path))
        except (UnicodeError, SyntaxError) as exc:
            results.append(dict(path=str(path.relative_to(ROOT)),line=0,call="PARSE_ERROR",note=str(exc)))
            continue
        imports=set()
        for n in ast.walk(tree):
            if isinstance(n,ast.Import):
                for a in n.names:
                    if a.name=="swisseph": imports.add(a.asname or "swisseph")
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute):
                owner=n.func.value
                if isinstance(owner,ast.Name) and owner.id in imports and n.func.attr in ("calc_ut","set_sid_mode","set_ephe_path","close","get_ayanamsa_ut"):
                    results.append(dict(path=str(path.relative_to(ROOT)),
                        line=n.lineno,call=f"{owner.id}.{n.func.attr}",
                        note="CHECK_WRAPPER_OR_EXPLICIT_BACKEND"))
    return results


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=Path("evidence/static"))
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    rules=[describe_rule(r) for r in catalogue.RULES]
    with (args.output/"catalogue_trace.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=COLUMNS);w.writeheader();w.writerows(rules)
    calls=direct_calls()
    with (args.output/"direct_swisseph_calls.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=("path","line","call","note"));w.writeheader();w.writerows(calls)
    summary={"catalogue_entries":len(rules),
             "mapped_factories":sum(r["factory"]=="window_or_entry" for r in rules),
             "unregistered":sum(r["audit_status"]=="UNREGISTERED_PREDICATE_REQUIRES_SCREEN" for r in rules),
             "direct_swiss_calls":len(calls),
             "status":"INVENTORY_ONLY_NOT_INDEPENDENT_VALIDATION"}
    (args.output/"summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(summary,sort_keys=True))
    return 0 if len({r["id"] for r in rules})==len(rules) else 1


if __name__=="__main__":
    raise SystemExit(main())
