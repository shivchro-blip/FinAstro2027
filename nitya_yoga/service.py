"""Service layer: the engine's logical API, one validated function per endpoint of the specification.

The parent application has no web server, database or authentication (it is Python tools plus static pages), so these
functions are exposed through the CLI (`python -m nitya_yoga ...`) and the static dashboard, never through an open
network port. A future HTTP layer can wrap them 1:1:

  GET  /nitya-yoga/configuration          get_configuration          POST /nitya-yoga/configuration      create_configuration
  POST /nitya-yoga/calculate              calculate                  GET  /nitya-yoga/intervals          get_intervals
  GET  /nitya-yoga/transitions            get_transitions            POST /nitya-yoga/market-data/import import_market_data
  GET  /nitya-yoga/data-quality           get_data_quality           POST /nitya-yoga/backtest/run       run_backtest
  GET  /nitya-yoga/backtest/results       get_results                GET  /nitya-yoga/backtest/yoga-performance  get_yoga_performance
  GET  /nitya-yoga/backtest/statistics    get_statistics             GET  /nitya-yoga/backtest/out-of-sample     get_out_of_sample
  GET  /nitya-yoga/backtest/export        export_run                 GET  /nitya-yoga/runs               list_runs

Every function validates its inputs (ValidationError), uses parameterised SQL only, paginates list results and returns
plain JSON-serialisable dicts. Mutating calls are written to the audit log.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import re

import yaml

from . import config as C, database as DB, market_data as MD, quality, runs
from .sessions import Schedule

NAME_RE = re.compile(r"^[a-z0-9_]{3,64}$")
MAX_PAGE = 1000


class ValidationError(ValueError):
    pass


def _name(v, field):
    if not isinstance(v, str) or not NAME_RE.match(v):
        raise ValidationError(f"{field}: 3-64 lower-case letters, digits or underscores")
    return v


def _page(page, size):
    try:
        page, size = int(page), int(size)
    except (TypeError, ValueError):
        raise ValidationError("page and page_size must be integers") from None
    if page < 1 or not 1 <= size <= MAX_PAGE:
        raise ValidationError(f"page >= 1 and 1 <= page_size <= {MAX_PAGE}")
    return page, size


def _date(v, field):
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError:
        raise ValidationError(f"{field}: ISO date expected") from None


def get_configuration(name: str = "research_v1") -> dict:
    return C.public(C.load(_name(name, "name")))


def list_configurations() -> list[str]:
    return sorted(p.stem for p in C.CONFIG_DIR.glob("research_*.yaml"))


def create_configuration(base: str, new_version: str, changes: dict, db_path=DB.DEFAULT_DB) -> dict:
    """A new configuration file derived from `base`; existing versions are never overwritten. The classification cannot be
    changed here (a new classification needs its own frozen file)."""
    _name(base, "base"), _name(new_version, "new_version")
    target = C.CONFIG_DIR / f"{new_version}.yaml"
    if target.exists():
        raise ValidationError(f"configuration {new_version} exists; versions are immutable")
    raw = yaml.safe_load((C.CONFIG_DIR / f"{base}.yaml").read_text())
    if "classification" in changes or "config_version" in changes:
        raise ValidationError("classification and config_version cannot be changed through this call")
    allowed = {"period", "data", "sessions", "horizons", "threshold_pct", "sensitivity_thresholds_pct", "costs", "statistics", "regimes", "risk_free_rate_annual", "instrument"}
    bad = set(changes) - allowed
    if bad:
        raise ValidationError(f"keys not changeable: {sorted(bad)}")
    raw.update(changes)
    raw["config_version"], raw["based_on"] = new_version, base
    try:
        C.validate(raw)
    except C.ConfigError as ex:
        raise ValidationError(str(ex)) from None
    target.write_text(f"# Derived from {base} on {DB.now_utc()}; changed: {sorted(changes)}\n" + yaml.safe_dump(raw, sort_keys=False))
    conn = DB.connect(db_path)
    DB.migrate(conn)
    DB.audit(conn, "create_configuration", "research_configuration", new_version, dict(base=base, changes=changes))
    conn.commit()
    return dict(config_version=new_version, path=str(target))


def calculate(name: str, with_independent=True, db_path=DB.DEFAULT_DB) -> dict:
    cfg = C.load(_name(name, "name"))
    conn = DB.connect(db_path)
    DB.migrate(conn)
    DB.register_configuration(conn, cfg, DB.ensure_project(conn))
    from .astronomy import Ephemeris
    cs, ivs, rep = runs.ensure_intervals(conn, cfg, Ephemeris(), with_independent)
    return dict(calc_set=cs, intervals=len(ivs), validation_status=rep["status"], summary=rep["summary"], calc_seconds=rep.get("calc_seconds"))


def _calc_set_for(conn, name):
    cfg = C.load(_name(name, "name"))
    from .astronomy import Ephemeris
    return runs.calc_set_id(cfg, Ephemeris())


def get_intervals(name: str, start: str, end: str, page=1, page_size=200, classification: str | None = None, db_path=DB.DEFAULT_DB) -> dict:
    page, size = _page(page, page_size)
    a, b = _date(start, "start"), _date(end, "end")
    if classification is not None and classification not in C.CLASSES:
        raise ValidationError(f"classification must be one of {C.CLASSES}")
    conn = DB.connect(db_path)
    cs = _calc_set_for(conn, name)
    q = "FROM yoga_intervals WHERE calc_set = ? AND date_ny BETWEEN ? AND ?"
    args = [cs, a.isoformat(), b.isoformat()]
    if classification:
        q += " AND classification = ?"
        args.append(classification)
    total = conn.execute("SELECT COUNT(*) " + q, args).fetchone()[0]
    rows = [dict(r) for r in conn.execute("SELECT * " + q + " ORDER BY start_utc LIMIT ? OFFSET ?", args + [size, (page - 1) * size])]
    return dict(total=total, page=page, page_size=size, items=rows)


def get_transitions(name: str, start: str, end: str, page=1, page_size=200, db_path=DB.DEFAULT_DB) -> dict:
    r = get_intervals(name, start, end, page, page_size, None, db_path)
    r["items"] = [dict(utc=i["start_utc"], new_york=i["start_ny"], to_yoga=i["yoga_number"], to_name=i["yoga_name"], classification=i["classification"],
                       boundary_deg=i["start_combined"]) for i in r["items"]]
    return r


def import_market_data(source: str, dataset: str, symbol: str = "GC=F", interval: str = "60m", path: str | None = None,
                       start: str | None = None, end: str | None = None, db_path=DB.DEFAULT_DB) -> dict:
    _name(dataset, "dataset")
    conn = DB.connect(db_path)
    DB.migrate(conn)
    if source == "yahoo":
        if interval not in MD.YAHOO_INTERVAL_SECONDS:
            raise ValidationError(f"interval must be one of {sorted(MD.YAHOO_INTERVAL_SECONDS)}")
        return MD.import_yahoo(conn, symbol, interval, dataset)
    if source == "parent_daily":
        return MD.import_parent_daily(conn, dataset)
    if source == "csv":
        if not path:
            raise ValidationError("path required for csv")
        return MD.import_csv(conn, path, dataset, "CSV file", symbol, interval, "bid_ask" if interval == "1m" else "last_trade")
    if source == "dukascopy":
        return MD.import_dukascopy(conn, symbol, _date(start, "start"), _date(end, "end"), dataset)
    raise ValidationError("source must be yahoo, parent_daily, csv or dukascopy")


def get_data_quality(dataset: str, session: str = "comex_globex_v1", db_path=DB.DEFAULT_DB) -> dict:
    _name(dataset, "dataset")
    if session not in ("comex_globex_v1", "nyse_v1"):
        raise ValidationError("unknown session")
    conn = DB.connect(db_path)
    bars, src = MD.load_bars(conn, dataset)
    if not len(bars):
        return dict(dataset=dataset, status="empty")
    a = dt.datetime.fromtimestamp(int(bars.ts_start[0]), dt.timezone.utc).date()
    b = dt.datetime.fromtimestamp(int(bars.ts_end[-1]), dt.timezone.utc).date()
    rep = quality.report(bars, MD.YAHOO_INTERVAL_SECONDS.get(src["interval"], 60), Schedule(session, a, b))
    return dict(dataset=dataset, session=session, data_sha256=bars.sha256(), **rep)


def run_backtest(name: str, force_new=False, db_path=DB.DEFAULT_DB) -> dict:
    return runs.run(_name(name, "name"), db_path=db_path, force_new=bool(force_new))


def list_runs(page=1, page_size=50, db_path=DB.DEFAULT_DB) -> dict:
    page, size = _page(page, page_size)
    conn = DB.connect(db_path)
    DB.migrate(conn)
    rows = conn.execute("SELECT r.run_id, r.created_utc, r.finished_utc, r.status, c.config_version, r.results_sha256, r.error FROM research_runs r "
                        "JOIN research_configurations c USING (configuration_id) ORDER BY r.created_utc DESC LIMIT ? OFFSET ?", (size, (page - 1) * size)).fetchall()
    return dict(page=page, page_size=size, items=[dict(r) for r in rows])


def _run(run_id):
    if not isinstance(run_id, str) or not re.match(r"^NY\d{8}T\d{6}Z-[0-9a-f]{8}$", run_id):
        raise ValidationError("run_id has the form NYYYYYMMDDTHHMMSSZ-xxxxxxxx")
    return runs.load_results(run_id)


def get_results(run_id: str) -> dict:
    r = _run(run_id)
    return {k: r[k] for k in ("run_id", "provenance", "coverage", "timing", "astronomy_validation", "multiple_testing_family_size")}


def get_yoga_performance(run_id: str, session="comex_globex_v1", horizon="H24", split="all", threshold=0.0) -> dict:
    r = _run(run_id)
    rows = [a for a in r["accuracy"] if a["session"] == session and a["horizon"] == horizon and a["split"] == split and a["threshold_pct"] == float(threshold)]
    if not rows:
        raise ValidationError("no rows for that session / horizon / split / threshold")
    return dict(run_id=run_id, items=rows)


def get_statistics(run_id: str) -> dict:
    r = _run(run_id)
    return dict(run_id=run_id, primary_tests=r["primary_tests"], benchmarks=r["benchmarks"], dimensions=r["dimensions"])


def get_out_of_sample(run_id: str) -> dict:
    r = _run(run_id)
    return dict(run_id=run_id, accuracy=[a for a in r["accuracy"] if a["split"] == "test"],
                tests=[t for t in r["primary_tests"] if t["split"] == "test"], performance=[p for p in r["performance"] if p["split"] == "test"])


def export_run(run_id: str, kind: str, fmt: str, out_dir: str) -> dict:
    _run(run_id)
    from .exports import export
    p = export(run_id, kind, fmt, pathlib.Path(out_dir))
    return dict(path=str(p))
