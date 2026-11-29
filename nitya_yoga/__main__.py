"""Command line for the Nitya Yoga Research Engine.

    python -m nitya_yoga migrate | rollback [--to N]
    python -m nitya_yoga configs | config NAME
    python -m nitya_yoga calculate NAME [--no-independent]
    python -m nitya_yoga intervals NAME START END [--page P] [--size S] [--class BULLISH]
    python -m nitya_yoga import yahoo DATASET --symbol GC=F --interval 60m
    python -m nitya_yoga import parent_daily DATASET
    python -m nitya_yoga import csv DATASET --path FILE --interval 1m
    python -m nitya_yoga import dukascopy DATASET --symbol XAUUSD --start 2015-01-01 --end 2026-11-28
    python -m nitya_yoga quality DATASET [--session nyse_v1]
    python -m nitya_yoga run NAME [--new]
    python -m nitya_yoga runs
    python -m nitya_yoga export RUN_ID KIND FORMAT OUT_DIR      # KIND: transitions observations yoga_performance accuracy
                                                                 #       statistics out_of_sample performance data_quality full
    python -m nitya_yoga dashboard RUN_ID [RUN_ID ...] [--out FILE]
"""
from __future__ import annotations

import argparse
import json
import sys

from . import database as DB, service


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m nitya_yoga", description="Financial Astrology - Nitya Yoga Research Engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("migrate")
    r = sub.add_parser("rollback")
    r.add_argument("--to", type=int, default=0)
    sub.add_parser("configs")
    c = sub.add_parser("config")
    c.add_argument("name")
    c = sub.add_parser("calculate")
    c.add_argument("name")
    c.add_argument("--no-independent", action="store_true")
    c = sub.add_parser("intervals")
    c.add_argument("name"), c.add_argument("start"), c.add_argument("end")
    c.add_argument("--page", default=1), c.add_argument("--size", default=200), c.add_argument("--class", dest="cls")
    c = sub.add_parser("import")
    c.add_argument("source", choices=["yahoo", "parent_daily", "csv", "dukascopy"])
    c.add_argument("dataset")
    c.add_argument("--symbol", default="GC=F"), c.add_argument("--interval", default="60m"), c.add_argument("--path")
    c.add_argument("--start"), c.add_argument("--end")
    c = sub.add_parser("quality")
    c.add_argument("dataset"), c.add_argument("--session", default="comex_globex_v1")
    c = sub.add_parser("run")
    c.add_argument("name"), c.add_argument("--new", action="store_true")
    sub.add_parser("runs")
    c = sub.add_parser("export")
    c.add_argument("run_id"), c.add_argument("kind"), c.add_argument("fmt"), c.add_argument("out_dir")
    c = sub.add_parser("dashboard")
    c.add_argument("run_ids", nargs="+"), c.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "migrate":
            out = dict(schema_version=DB.migrate(DB.connect()))
        elif a.cmd == "rollback":
            out = dict(schema_version=DB.rollback(DB.connect(), a.to))
        elif a.cmd == "configs":
            out = service.list_configurations()
        elif a.cmd == "config":
            out = service.get_configuration(a.name)
        elif a.cmd == "calculate":
            out = service.calculate(a.name, with_independent=not a.no_independent)
        elif a.cmd == "intervals":
            out = service.get_intervals(a.name, a.start, a.end, a.page, a.size, a.cls)
        elif a.cmd == "import":
            out = service.import_market_data(a.source, a.dataset, a.symbol, a.interval, a.path, a.start, a.end)
        elif a.cmd == "quality":
            out = service.get_data_quality(a.dataset, a.session)
        elif a.cmd == "run":
            out = service.run_backtest(a.name, a.new)
        elif a.cmd == "runs":
            out = service.list_runs()
        elif a.cmd == "export":
            out = service.export_run(a.run_id, a.kind, a.fmt, a.out_dir)
        else:
            from .dashboard import write
            out = dict(path=str(write(a.run_ids, a.out)))
    except service.ValidationError as ex:
        print(f"invalid request: {ex}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
