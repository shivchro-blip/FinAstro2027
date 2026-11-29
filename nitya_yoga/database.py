"""SQLite storage for the Nitya Yoga engine: versioned migrations with rollback, parameterised queries only, audit log.

The database lives in build/nitya_yoga/ (git-ignored; rebuildable). It is separate from anything the parent project
stores. Completed runs are protected by triggers (see migrations/0001_initial.up.sql).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sqlite3

from .config import ROOT

PKG = pathlib.Path(__file__).resolve().parent
MIGRATIONS = PKG / "migrations"
DEFAULT_DB = ROOT / "build" / "nitya_yoga" / "nitya_yoga.sqlite"


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def connect(path: pathlib.Path | str = DEFAULT_DB) -> sqlite3.Connection:
    path = pathlib.Path(path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if str(path) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_utc TEXT NOT NULL)")
    return conn


def _versions():
    return sorted(int(p.name.split("_")[0]) for p in MIGRATIONS.glob("*.up.sql"))


def current_version(conn) -> int:
    r = conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0]
    return r or 0


def migrate(conn) -> int:
    for v in _versions():
        if v > current_version(conn):
            sql = next(MIGRATIONS.glob(f"{v:04d}_*.up.sql")).read_text()
            with conn:
                conn.executescript("BEGIN;" + sql + f";INSERT INTO schema_migrations VALUES ({v}, '{now_utc()}');COMMIT;")
    return current_version(conn)


def rollback(conn, to_version: int = 0) -> int:
    for v in sorted(_versions(), reverse=True):
        if to_version < v <= current_version(conn):
            sql = next(MIGRATIONS.glob(f"{v:04d}_*.down.sql")).read_text()
            conn.executescript("BEGIN;" + sql + f";DELETE FROM schema_migrations WHERE version = {v};COMMIT;")
    return current_version(conn)


def audit(conn, action: str, object_type: str, object_id: str, details: dict | None = None, actor: str = "cli"):
    conn.execute("INSERT INTO audit_logs (ts_utc, actor, action, object_type, object_id, details_json) VALUES (?,?,?,?,?,?)",
                 (now_utc(), actor, action, object_type, str(object_id), json.dumps(details or {}, default=str)))


def ensure_project(conn, name="Nitya Yoga gold research", description="Financial Astrology - Nitya Yoga Research Engine") -> int:
    r = conn.execute("SELECT project_id FROM research_projects WHERE name = ?", (name,)).fetchone()
    if r:
        return r[0]
    cur = conn.execute("INSERT INTO research_projects (name, description, created_utc) VALUES (?,?,?)", (name, description, now_utc()))
    return cur.lastrowid


def register_configuration(conn, cfg: dict, project_id: int) -> int:
    """Store a configuration version once; a version whose content changed is refused (create a new version)."""
    from .config import public
    cl = cfg["_classification"]
    r = conn.execute("SELECT classification_hash FROM yoga_classifications WHERE classification_version = ?", (cl["version"],)).fetchone()
    if r and r[0] != cl["hash"]:
        raise ValueError(f"classification {cl['version']} changed since it was first used; create a new classification version")
    if not r:
        conn.execute("INSERT INTO yoga_classifications VALUES (?,?,?,?)", (cl["version"], cl["hash"], json.dumps(cl), now_utc()))
    r = conn.execute("SELECT configuration_id, config_hash FROM research_configurations WHERE config_version = ?", (cfg["config_version"],)).fetchone()
    if r:
        if r["config_hash"] != cfg["hash"]:
            raise ValueError(f"configuration {cfg['config_version']} changed since it was first used; create a new config_version")
        return r["configuration_id"]
    cur = conn.execute("INSERT INTO research_configurations (project_id, config_version, config_hash, classification_version, content_json, created_utc) "
                       "VALUES (?,?,?,?,?,?)", (project_id, cfg["config_version"], cfg["hash"], cl["version"], json.dumps(public(cfg), default=str), now_utc()))
    audit(conn, "register_configuration", "research_configuration", cfg["config_version"], {"hash": cfg["hash"]})
    return cur.lastrowid
