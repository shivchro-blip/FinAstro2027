"""Exports of one research run: CSV, XLSX, JSON and a PDF research report. Every file carries the run ID and the
generation time; every table comes from the run's stored results, so an export always matches its run exactly.

Spreadsheet safety: text cells beginning with = + - @ or a tab / carriage return are prefixed with an apostrophe
(CSV/formula injection, OWASP); numbers are written as numbers. Output names are fixed per kind and written inside the
chosen directory only.
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import io
import json
import pathlib

from .runs import RUNS_DIR, load_results

KINDS = ("transitions", "observations", "yoga_performance", "accuracy", "statistics", "out_of_sample", "performance", "data_quality", "full")
DANGEROUS = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(v):
    if isinstance(v, str) and v.startswith(DANGEROUS):
        return "'" + v
    return v


def _rows(results: dict, kind: str, run_dir: pathlib.Path, db_path=None) -> list[dict]:
    if kind == "accuracy":
        return results["accuracy"]
    if kind == "yoga_performance":
        return [r for r in results["accuracy"] if r["group"] not in ("ALL8", "BULLISH", "BEARISH", "NEUTRAL")]
    if kind == "out_of_sample":
        return [r for r in results["accuracy"] if r["split"] == "test"]
    if kind == "statistics":
        return [{k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in r.items()} for r in results["primary_tests"]]
    if kind == "performance":
        return [{k: v for k, v in r.items() if k != "equity_curve"} for r in results["performance"]]
    if kind == "data_quality":
        out = []
        for sess, rep in results["data_quality"].items():
            for name, c in rep.get("checks", {}).items():
                out.append(dict(session=sess, check=name, count=c["count"], detail=c["detail"], examples="; ".join(c["examples"])))
        return out
    if kind == "observations":
        with gzip.open(run_dir / "observations.csv.gz", "rt", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    if kind == "transitions":
        from . import database as DB
        conn = DB.connect(db_path or DB.DEFAULT_DB)
        cs = results["provenance"]["calc_set"]
        return [dict(r) for r in conn.execute("SELECT * FROM yoga_intervals WHERE calc_set = ? ORDER BY start_utc", (cs,))]
    raise ValueError(f"unknown export kind {kind}; choose from {KINDS}")


def _flat(rows):
    out = []
    for r in rows:
        out.append({k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in r.items()})
    return out


def export(run_id: str, kind: str, fmt: str, out_dir: pathlib.Path, runs_dir: pathlib.Path = RUNS_DIR, db_path=None) -> pathlib.Path:
    if kind not in KINDS:
        raise ValueError(f"unknown export kind {kind}")
    if fmt not in ("csv", "xlsx", "json", "pdf"):
        raise ValueError("format must be csv, xlsx, json or pdf")
    results = load_results(run_id, runs_dir)
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    meta = dict(run_id=run_id, generated_utc=stamp, config_version=results["provenance"]["config_version"], kind=kind)
    if fmt == "pdf":
        from .report_pdf import build
        p = out_dir / f"nitya_yoga_{run_id}_report.pdf"
        build(results, p, stamp)
        return p
    if kind == "full":
        if fmt != "json":
            raise ValueError("the full export is JSON")
        p = out_dir / f"nitya_yoga_{run_id}_full.json"
        p.write_text(json.dumps(dict(meta=meta, results=results), indent=1, default=str))
        return p
    rows = _flat(_rows(results, kind, runs_dir / run_id, db_path))
    base = out_dir / f"nitya_yoga_{run_id}_{kind}"
    if fmt == "json":
        p = base.with_suffix(".json")
        p.write_text(json.dumps(dict(meta=meta, rows=rows), indent=1, default=str))
    elif fmt == "csv":
        p = base.with_suffix(".csv")
        cols = list(dict.fromkeys(k for r in rows for k in r))
        buf = io.StringIO()
        buf.write(f"# run_id={run_id} generated_utc={stamp} config={meta['config_version']} kind={kind}\n")
        w = csv.DictWriter(buf, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: safe_cell(r.get(k)) for k in cols})
        p.write_text(buf.getvalue())
    else:
        from openpyxl import Workbook
        p = base.with_suffix(".xlsx")
        wb = Workbook()
        ws = wb.active
        ws.title = kind[:31]
        cols = list(dict.fromkeys(k for r in rows for k in r))
        ws.append([f"run_id={run_id}", f"generated_utc={stamp}", f"config={meta['config_version']}"])
        ws.append(cols)
        for r in rows:
            ws.append([safe_cell(r.get(k)) for k in cols])
        wb.save(p)
    return p
