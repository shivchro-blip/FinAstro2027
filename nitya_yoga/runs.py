"""Reproducible research runs: provenance, duplicate-run prevention, immutable results, failure recording.

A run's fingerprint is the hash of: configuration hash (with classification), calculation-set hash (astronomy settings,
ephemeris files, software version), the SHA-256 of the exact price rows used, and the code version (git commit). A
completed run with the same fingerprint is returned instead of computing a duplicate (force a new one with
force_new=True). Every run - completed or failed - stays in the database; triggers forbid changing or deleting it, and
its artifacts in build/nitya_yoga/runs/<run_id>/ are written once and made read-only.
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import os
import pathlib
import platform
import subprocess
import time
import traceback

import numpy as np
import pandas as pd

from . import __version__, alignment, astronomy, backtest, config as C, database as DB, market_data as MD, quality, regimes, validation
from .sessions import Schedule
from .yoga_engine import intervals_for_period

RUNS_DIR = C.ROOT / "build" / "nitya_yoga" / "runs"
REGIME_DATASET = "gcf_daily_settlement"


def git_commit() -> str:
    try:
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=C.ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "nitya_yoga"], cwd=C.ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
        return sha + ("+uncommitted-nitya_yoga-changes" if dirty else "")
    except Exception:
        return "unknown"


def code_hash() -> str:
    """SHA-256 over the engine's source and configuration files (catches uncommitted changes the git commit cannot show)."""
    h = hashlib.sha256()
    pkg = pathlib.Path(__file__).resolve().parent
    for f in sorted(list(pkg.glob("*.py")) + list((pkg / "configs").glob("*.yaml")) + list((pkg / "migrations").glob("*.sql"))):
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def calc_set_id(cfg: dict, eph: astronomy.Ephemeris) -> str:
    return C.canonical_hash(dict(astrology=cfg["astrology"], period=cfg["period"], classification=cfg["_classification"]["hash"], ephemeris=eph.provenance(),
                                 software=__version__))[:24]


def ensure_intervals(conn, cfg, eph, with_independent=True) -> tuple[str, list[dict], dict]:
    """Intervals of the configured period (stored once per calculation set) and their validation report."""
    cs = calc_set_id(cfg, eph)
    s, e = cfg["_period"]
    t0 = time.perf_counter()
    ivs, tr = intervals_for_period(eph, s, e, cfg["_classification"], cfg["config_version"], __version__)
    calc_s = time.perf_counter() - t0
    have = conn.execute("SELECT COUNT(*) FROM yoga_intervals WHERE calc_set = ?", (cs,)).fetchone()[0]
    if not have:
        cols = ("calc_id", "date_ny", "yoga_number", "yoga_name", "classification", "start_utc", "end_utc", "start_ny", "end_ny", "start_jd_ut", "end_jd_ut",
                "start_combined", "end_combined", "sun_sidereal", "moon_sidereal", "ayanamsa", "ephemeris_version", "software_version", "config_version",
                "classification_version", "validation_status")
        conn.executemany(f"INSERT OR IGNORE INTO yoga_intervals (calc_set, {', '.join(cols)}) VALUES ({', '.join('?' * (len(cols) + 1))})",
                         [(cs, *(iv[c] for c in cols)) for iv in ivs])
        conn.executemany("INSERT OR IGNORE INTO astronomical_positions VALUES (?,?,?,?,?,?,?,?,?)",
                         [(cs, iv["start_jd_ut"], iv["start_utc"], iv["sun_tropical"], iv["moon_tropical"], iv["ayanamsa"], iv["sun_sidereal"],
                           iv["moon_sidereal"], iv["start_combined_computed"]) for iv in ivs])
        DB.audit(conn, "calculate_intervals", "calc_set", cs, dict(intervals=len(ivs), seconds=round(calc_s, 2)))
        conn.commit()
    v = conn.execute("SELECT report_json FROM validation_results WHERE calc_set = ? AND status = 'passed' ORDER BY validation_id DESC LIMIT 1", (cs,)).fetchone()
    if v:
        rep = json.loads(v[0])
    else:
        t1 = time.perf_counter()
        rep = validation.report(ivs, tr, eph, with_independent=with_independent)
        rep["seconds"] = round(time.perf_counter() - t1, 1)
        conn.execute("INSERT INTO validation_results (calc_set, created_utc, status, report_json) VALUES (?,?,?,?)",
                     (cs, DB.now_utc(), rep["status"], json.dumps(rep, default=str)))
        DB.audit(conn, "validate_intervals", "calc_set", cs, dict(status=rep["status"]))
        conn.commit()
    rep["calc_seconds"] = round(calc_s, 2)
    return cs, ivs, rep


def _split(date_ny: str, sp: dict) -> str | None:
    d = dt.date.fromisoformat(date_ny)
    for k, (a, b) in sp.items():
        if a <= d <= b:
            return k
    return None


def _write_once(path: pathlib.Path, data: bytes):
    path.write_bytes(data)
    os.chmod(path, 0o444)


def run(config_name: str, db_path=DB.DEFAULT_DB, force_new=False, with_independent=True, runs_dir: pathlib.Path = RUNS_DIR, progress=print) -> dict:
    cfg = C.load(config_name)
    conn = DB.connect(db_path)
    DB.migrate(conn)
    pid = DB.ensure_project(conn)
    cid = DB.register_configuration(conn, cfg, pid)
    conn.commit()
    eph = astronomy.Ephemeris()
    timing = {}
    t0 = time.perf_counter()
    cs, ivs, vrep = ensure_intervals(conn, cfg, eph, with_independent)
    timing["intervals_and_validation_s"] = round(time.perf_counter() - t0, 2)
    if vrep["status"] == "failed":
        raise RuntimeError("astronomical validation failed; market backtesting is blocked until it passes")
    s, e = cfg["_period"]
    t_lo = dt.datetime.combine(s - dt.timedelta(days=3), dt.time(0), dt.timezone.utc).timestamp()
    t_hi = dt.datetime.combine(e + dt.timedelta(days=40), dt.time(0), dt.timezone.utc).timestamp()
    bars, src = MD.load_bars(conn, cfg["data"]["dataset"], t_lo, t_hi)
    data_sha = bars.sha256()
    hist, _ = MD.load_bars(conn, REGIME_DATASET)
    fp = C.canonical_hash(dict(config=cfg["hash"], calc_set=cs, data=data_sha, regime_data=hist.sha256(), code=__version__, code_hash=code_hash()))
    if not force_new:
        prev = conn.execute("SELECT run_id FROM research_runs WHERE fingerprint = ? AND status = 'completed' ORDER BY created_utc DESC LIMIT 1", (fp,)).fetchone()
        if prev:
            progress(f"identical completed run exists: {prev[0]} (use force_new to compute another)")
            return dict(run_id=prev[0], duplicate=True)
    lock = runs_dir / f".lock_{cfg['config_version']}"
    runs_dir.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
    except FileExistsError:
        raise RuntimeError(f"another run of {cfg['config_version']} is in progress (lock {lock}); remove the lock only if no run is active") from None
    created = dt.datetime.now(dt.timezone.utc)
    run_id = f"NY{created:%Y%m%dT%H%M%SZ}-{fp[:8]}"
    out_dir = runs_dir / run_id
    prov = dict(run_id=run_id, created_utc=created.isoformat(timespec="seconds"), period=[str(s), str(e)], instrument=cfg["instrument"],
                data=dict(dataset=cfg["data"]["dataset"], provider=src["provider"], symbol=src["symbol"], interval=src["interval"], price_basis=src["price_basis"],
                          sha256=data_sha, rows=len(bars), first=dt.datetime.fromtimestamp(int(bars.ts_start[0]), dt.timezone.utc).isoformat() if len(bars) else None,
                          last=dt.datetime.fromtimestamp(int(bars.ts_end[-1]), dt.timezone.utc).isoformat() if len(bars) else None),
                regime_data=dict(dataset=REGIME_DATASET, sha256=hist.sha256(), rows=len(hist)),
                ephemeris=eph.provenance(), calc_set=cs, software_version=__version__, git_commit=git_commit(), code_sha256=code_hash(), python=platform.python_version(),
                numpy=np.__version__, pandas=pd.__version__, config_version=cfg["config_version"], config_hash=cfg["hash"],
                classification_version=cfg["_classification"]["version"], sessions=cfg["sessions"], entry=cfg["entry"], horizons=cfg["horizons"],
                threshold_pct=cfg["threshold_pct"], costs=cfg["costs"], statistics=cfg["statistics"], seed=cfg["statistics"]["seed"])
    conn.execute("INSERT INTO research_runs (run_id, project_id, configuration_id, source_id, created_utc, status, fingerprint, provenance_json, artifacts_dir) "
                 "VALUES (?,?,?,?,?,?,?,?,?)", (run_id, pid, cid, src["source_id"], prov["created_utc"], "running", fp, json.dumps(prov, default=str), str(out_dir)))
    DB.audit(conn, "start_run", "research_run", run_id, dict(config=cfg["config_version"]))
    conn.commit()
    try:
        progress(f"{run_id}: {len(ivs)} intervals, {len(bars)} price rows ({src['interval']} {src['symbol']})")
        qrep = {}
        for sv in (cfg["sessions"]["primary"], cfg["sessions"]["secondary"]):
            sch_q = Schedule(sv, s - dt.timedelta(days=10), e + dt.timedelta(days=45))
            qrep[sv] = quality.report(bars, MD.YAHOO_INTERVAL_SECONDS.get(src["interval"], 60), sch_q)
        conn.execute("INSERT INTO data_quality_reports (source_id, created_utc, data_sha256, status, report_json) VALUES (?,?,?,?,?)",
                     (src["source_id"], DB.now_utc(), data_sha, qrep[cfg["sessions"]["primary"]]["status"], json.dumps(qrep, default=str)))
        dh = regimes.DailyHistory(hist.ts_end, hist.close, cfg["regimes"])
        records = []
        t1 = time.perf_counter()
        for sv in (cfg["sessions"]["primary"], cfg["sessions"]["secondary"]):
            sch = Schedule(sv, s - dt.timedelta(days=10), e + dt.timedelta(days=45))
            records += alignment.align(ivs, bars, sch, cfg, src["price_basis"])
        timing["alignment_s"] = round(time.perf_counter() - t1, 2)
        for k, r in enumerate(records):
            r["obs_id"] = k
            r["split"] = _split(r["date_ny"], cfg["_splits"])
            r["year"] = r["date_ny"][:4]
            r["month"] = r["date_ny"][5:7]
            if r["eligible"]:
                rg = dh.regime(r["entry_ts"])
                bl = dh.baselines(r["entry_ts"])
                r.update(regime_trend=rg["trend"], regime_vol=rg["volatility"], regime_momentum=rg["momentum"],
                         base_prev_session=bl["prev_session"], base_ma_trend=bl["ma_trend"], base_trailing_drift=bl["trailing_drift"])
        df = backtest.frame(records)
        selected = [y["name"] for y in cfg["_classification"]["yogas"].values() if y["direction"] != 0]
        t2 = time.perf_counter()
        acc = backtest.accuracy_tables(df, cfg, selected)
        fam = backtest.adjust(acc)
        dims = {c: backtest.by_dimension(df, cfg, c) for c in ("year", "month", "regime_trend", "regime_vol", "regime_momentum")}
        timing["accuracy_s"] = round(time.perf_counter() - t2, 2)
        t3 = time.perf_counter()
        tests = backtest.primary_tests(df, ivs, cfg, cfg["_classification"])
        timing["statistics_s"] = round(time.perf_counter() - t3, 2)
        perf = backtest.performance(df, cfg)
        bench = backtest.benchmarks(df, cfg)
        dist = backtest.distributions(df)
        timing["total_s"] = round(time.perf_counter() - t0, 2)
        results = dict(run_id=run_id, provenance=prov, astronomy_validation=vrep, data_quality=qrep, timing=timing, multiple_testing_family_size=fam,
                       accuracy=acc, dimensions=dims, primary_tests=tests, performance=perf, benchmarks=bench, distributions=dist,
                       coverage=dict(intervals=len(ivs), observations=len(records), eligible=int(df["eligible"].sum()),
                                     reasons=df.groupby("reason").size().to_dict()))
        blob = json.dumps(results, default=lambda o: o.item() if hasattr(o, "item") else str(o), sort_keys=True).encode()
        obs_cols = ["obs_id", "session", "horizon", "horizon_kind", "interval_start_utc", "interval_end_utc", "yoga_number", "yoga_name", "classification",
                    "direction", "eligible", "reason", "entry_utc", "entry_price", "entry_delay_s", "target_utc", "exit_utc", "exit_price", "exit_delay_s",
                    "raw_return_pct", "log_return", "directional_return_pct", "outcome", "mfe_pct", "mae_pct", "mfe_usd", "mae_usd", "split",
                    "regime_trend", "regime_vol", "regime_momentum", "price_basis"]
        df["outcome"] = np.where(df["eligible"] == 1, np.where(df["direction"] == 0, "no call",
                                 backtest.outcome(df["raw_return_pct"].fillna(0).to_numpy(float), df["direction"].to_numpy(int), cfg["threshold_pct"])), None)
        for c in obs_cols:
            if c not in df:
                df[c] = None
        rows = [tuple(None if (isinstance(v, float) and np.isnan(v)) else (v.item() if hasattr(v, "item") else v) for v in r)
                for r in df[obs_cols].itertuples(index=False, name=None)]
        conn.executemany(f"INSERT INTO aligned_observations (run_id, {', '.join(obs_cols)}) VALUES (?{', ?' * len(obs_cols)})", [(run_id, *r) for r in rows])
        conn.executemany("INSERT INTO backtest_results VALUES (?,?,?)",
                         [(run_id, f"accuracy|{r['split']}|{r['session']}|{r['horizon']}|{r['group']}|{r['threshold_pct']}", json.dumps(r, default=str)) for r in acc] +
                         [(run_id, f"performance|{r['split']}|{r['session']}|{r['horizon']}|{r['cost_scenario']}", json.dumps(r, default=str)) for r in perf])
        conn.executemany("INSERT INTO statistical_results VALUES (?,?,?,?,?,?,?)",
                         [(run_id, f"primary|{r['split']}|{r['session']}|{r['horizon']}", "primary ALL8 tests", r.get("p_binom_gt50"), r.get("p_bh"), r.get("p_holm"),
                           json.dumps(r, default=str)) for r in tests])
        out_dir.mkdir(parents=True, exist_ok=False)
        _write_once(out_dir / "results.json", blob)
        with gzip.open(out_dir / "observations.csv.gz", "wt", encoding="utf-8", newline="") as fh:
            df[obs_cols].to_csv(fh, index=False)
        os.chmod(out_dir / "observations.csv.gz", 0o444)
        _write_once(out_dir / "run.json", json.dumps(prov, indent=1, default=str).encode())
        sha = hashlib.sha256(blob).hexdigest()
        conn.execute("UPDATE research_runs SET status = 'completed', finished_utc = ?, results_sha256 = ? WHERE run_id = ?", (DB.now_utc(), sha, run_id))
        DB.audit(conn, "complete_run", "research_run", run_id, dict(results_sha256=sha, timing=timing))
        conn.commit()
        progress(f"{run_id}: completed in {timing['total_s']} s")
        return dict(run_id=run_id, duplicate=False, results_sha256=sha, artifacts=str(out_dir))
    except BaseException as ex:
        conn.rollback()
        conn.execute("UPDATE research_runs SET status = 'failed', finished_utc = ?, error = ? WHERE run_id = ?",
                     (DB.now_utc(), f"{type(ex).__name__}: {ex}\n{traceback.format_exc()[-4000:]}", run_id))
        DB.audit(conn, "fail_run", "research_run", run_id, dict(error=str(ex)[:500]))
        conn.commit()
        raise
    finally:
        lock.unlink(missing_ok=True)
        conn.close()


def load_results(run_id: str, runs_dir: pathlib.Path = RUNS_DIR) -> dict:
    if not run_id.replace("-", "").replace("T", "").replace("Z", "").replace("NY", "").isalnum():
        raise ValueError("invalid run id")
    p = (runs_dir / run_id / "results.json").resolve()
    if runs_dir.resolve() not in p.parents:
        raise ValueError("invalid run id")
    return json.loads(p.read_text())
