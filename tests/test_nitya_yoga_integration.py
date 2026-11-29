"""Nitya Yoga end to end on synthetic data: migrations, runs, immutability, reproducibility, failures, exports, service, dashboard."""
import json
import os
import sqlite3
import stat

import pytest

from nitya_yoga import backtest, database as DB, exports, runs, service
from nitya_yoga import dashboard
from tests.nitya_yoga_fixtures import make_config, make_db


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("it")
    db = make_db(tmp)
    cfgp = make_config(tmp)
    out = runs.run(str(cfgp), db_path=db, with_independent=False, runs_dir=tmp / "runs", progress=lambda *a: None)
    return tmp, db, cfgp, out


def test_migrate_and_rollback(tmp_path):
    conn = DB.connect(tmp_path / "m.sqlite")
    assert DB.migrate(conn) == 1 and DB.migrate(conn) == 1                       # idempotent
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for t in ("research_projects", "research_configurations", "research_runs", "astronomical_positions", "yoga_intervals", "yoga_classifications",
              "market_data_sources", "market_data", "market_sessions", "aligned_observations", "backtest_results", "statistical_results",
              "validation_results", "data_quality_reports", "audit_logs"):
        assert t in tables
    assert DB.rollback(conn, 0) == 0
    assert {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")} == {"schema_migrations"}


def test_run_completes_with_provenance(env):
    tmp, db, _, out = env
    conn = DB.connect(db)
    r = conn.execute("SELECT * FROM research_runs WHERE run_id = ?", (out["run_id"],)).fetchone()
    assert r["status"] == "completed" and r["results_sha256"] == out["results_sha256"]
    prov = json.loads(r["provenance_json"])
    for k in ("config_hash", "classification_version", "ephemeris", "git_commit", "code_sha256", "seed", "data", "statistics", "costs", "horizons", "threshold_pct"):
        assert k in prov
    assert prov["data"]["sha256"] and conn.execute("SELECT COUNT(*) FROM aligned_observations WHERE run_id = ?", (out["run_id"],)).fetchone()[0] > 0
    res = runs.load_results(out["run_id"], tmp / "runs")
    assert res["coverage"]["eligible"] > 0 and res["accuracy"] and res["primary_tests"]


def test_completed_run_is_immutable(env):
    tmp, db, _, out = env
    conn = DB.connect(db)
    for sql in ("UPDATE research_runs SET status = 'running' WHERE run_id = ?", "DELETE FROM research_runs WHERE run_id = ?",
                "DELETE FROM aligned_observations WHERE run_id = ?", "UPDATE aligned_observations SET raw_return_pct = 1 WHERE run_id = ?"):
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute(sql, (out["run_id"],))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("INSERT INTO backtest_results VALUES (?, 'x', '{}')", (out["run_id"],))
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM audit_logs")
    conn.rollback()
    conn.close()
    f = tmp / "runs" / out["run_id"] / "results.json"
    assert not (os.stat(f).st_mode & stat.S_IWUSR)


def test_duplicate_run_prevented_and_reproducible(env):
    tmp, db, cfgp, out = env
    again = runs.run(str(cfgp), db_path=db, with_independent=False, runs_dir=tmp / "runs", progress=lambda *a: None)
    assert again["duplicate"] and again["run_id"] == out["run_id"]
    new = runs.run(str(cfgp), db_path=db, with_independent=False, runs_dir=tmp / "runs", force_new=True, progress=lambda *a: None)
    assert new["run_id"] != out["run_id"]
    a, b = runs.load_results(out["run_id"], tmp / "runs"), runs.load_results(new["run_id"], tmp / "runs")
    def strip(r):
        r = {k: v for k, v in r.items() if k not in ("run_id", "provenance", "timing")}
        r["astronomy_validation"] = {k: v for k, v in r["astronomy_validation"].items() if k not in ("seconds", "calc_seconds")}
        return json.dumps(r, sort_keys=True, default=str)
    assert strip(a) == strip(b)                                                  # same inputs and seed -> identical results


def test_failed_run_is_recorded(env, monkeypatch):
    tmp, db, cfgp, _ = env
    monkeypatch.setattr(backtest, "primary_tests", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("injected failure")))
    with pytest.raises(RuntimeError):
        runs.run(str(cfgp), db_path=db, with_independent=False, runs_dir=tmp / "runs", force_new=True, progress=lambda *a: None)
    conn = DB.connect(db)
    r = conn.execute("SELECT status, error FROM research_runs ORDER BY created_utc DESC, rowid DESC LIMIT 1").fetchone()
    assert r["status"] == "failed" and "injected failure" in r["error"]
    assert not list((tmp / "runs").glob(".lock_*"))


def test_exports_all_formats_and_injection_safe(env, tmp_path):
    tmp, db, _, out = env
    rid = out["run_id"]
    for kind, fmt in (("accuracy", "csv"), ("accuracy", "xlsx"), ("yoga_performance", "json"), ("statistics", "csv"), ("out_of_sample", "csv"),
                      ("performance", "csv"), ("data_quality", "xlsx"), ("observations", "csv"), ("transitions", "csv"), ("full", "json"), ("full", "pdf")):
        p = exports.export(rid, kind, fmt, tmp_path, runs_dir=tmp / "runs", db_path=db)
        assert p.exists() and p.stat().st_size > 0 and rid in p.name
        if fmt == "csv":
            assert p.read_text().startswith(f"# run_id={rid}")
    assert exports.safe_cell("=HYPERLINK(1)") == "'=HYPERLINK(1)" and exports.safe_cell("-1+2") == "'-1+2" and exports.safe_cell(-1.5) == -1.5
    with pytest.raises(ValueError):
        exports.export("../../etc", "accuracy", "csv", tmp_path, runs_dir=tmp / "runs")
    with pytest.raises(ValueError):
        exports.export(rid, "accuracy", "exe", tmp_path, runs_dir=tmp / "runs")


def test_service_validation():
    with pytest.raises(service.ValidationError):
        service.get_configuration("../research_v1")
    with pytest.raises(service.ValidationError):
        service._page(0, 10)
    with pytest.raises(service.ValidationError):
        service._page(1, 100000)
    with pytest.raises(service.ValidationError):
        service.get_results("NY2026; DROP TABLE research_runs")
    with pytest.raises(service.ValidationError):
        service.create_configuration("research_v1", "research_v1", {})       # versions are immutable
    with pytest.raises(service.ValidationError):
        service.create_configuration("research_v1", "brand_new_v9", {"classification": "x"})
    assert "research_v1" in service.list_configurations()


def test_dashboard_from_run(env):
    tmp, db, _, out = env
    data = dashboard.collect([out["run_id"]], db_path=db, runs_dir=tmp / "runs")
    codes = {}
    conn = DB.connect(db)
    cs = data["runs"][0]["provenance"]["calc_set"]
    for (_s, _e, _n, code, *_), row in zip(data["intervals"], conn.execute("SELECT classification FROM yoga_intervals WHERE calc_set = ? ORDER BY start_utc", (cs,))):
        codes.setdefault(row[0], set()).add(code)
    assert codes == {"BULLISH": {"B"}, "BEARISH": {"R"}, "NEUTRAL": {"N"}}
    p = dashboard.write([out["run_id"]], str(tmp / "d.html"), db_path=db, runs_dir=tmp / "runs")
    html = p.read_text()
    assert html.count("</script>") == 2 and out["run_id"] in html


def test_no_fabricated_results_without_runs():
    d = dashboard.JS
    assert "No completed research run yet" in d
