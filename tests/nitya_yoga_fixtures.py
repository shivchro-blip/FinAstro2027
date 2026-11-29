"""Synthetic market data and a small research configuration for the Nitya Yoga tests (never used for research results).

Hourly bars follow a seeded random walk during comex_globex_v1 hours, 1 Dec 2025 - 30 Apr 2026; daily settlements
(13:30 ET, weekdays) run from Jan 2023 so that regime look-backs (200 / 252 days) are filled.
"""
from __future__ import annotations

import datetime as dt
import pathlib
from zoneinfo import ZoneInfo

import numpy as np
import yaml

from nitya_yoga import database as DB, market_data as MD
from nitya_yoga.config import CONFIG_DIR
from nitya_yoga.sessions import Schedule

NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc


def hourly_rows(seed=7, start=dt.date(2025, 12, 1), end=dt.date(2026, 4, 30)):
    rng = np.random.default_rng(seed)
    sch = Schedule("comex_globex_v1", start, end)
    rows, price = [], 2000.0
    t = dt.datetime.combine(start, dt.time(0), UTC)
    stop = dt.datetime.combine(end, dt.time(0), UTC)
    while t < stop:
        if sch.is_open(t) and sch.is_open(t + dt.timedelta(minutes=59)):
            o = price
            c = o * (1 + rng.normal(0, 0.002))
            hi, lo = max(o, c) * (1 + abs(rng.normal(0, 0.0005))), min(o, c) * (1 - abs(rng.normal(0, 0.0005)))
            rows.append((int(t.timestamp()), int(t.timestamp()) + 3600, o, hi, lo, c, None, None, None))
            price = c
        t += dt.timedelta(hours=1)
    return rows


def daily_rows(seed=11, start=dt.date(2023, 1, 2), end=dt.date(2026, 4, 30)):
    rng = np.random.default_rng(seed)
    rows, price, d = [], 1800.0, start
    while d <= end:
        if d.weekday() < 5:
            price *= 1 + rng.normal(0.0003, 0.009)
            t = int(dt.datetime.combine(d, dt.time(13, 30), NY).timestamp())
            rows.append((t, t, price, price * 1.005, price * 0.995, price, None, None, None))
        d += dt.timedelta(days=1)
    return rows


def make_db(tmp: pathlib.Path):
    db = tmp / "test.sqlite"
    conn = DB.connect(db)
    DB.migrate(conn)
    s1 = MD.ensure_source(conn, "synthetic_60m", "synthetic test data", "SYN", "60m", "last_trade")
    MD.store(conn, s1, hourly_rows(), "synthetic", "", 0)
    s2 = MD.ensure_source(conn, "gcf_daily_settlement", "synthetic test data", "SYN", "1d", "settlement")
    MD.store(conn, s2, daily_rows(), "synthetic", "", 0)
    conn.close()
    return db


def make_config(tmp: pathlib.Path, version="test_synthetic_v1", **over) -> pathlib.Path:
    raw = yaml.safe_load((CONFIG_DIR / "research_v1_gcf_1h.yaml").read_text())
    raw.update(config_version=version, period={"start": "2026-01-05", "end": "2026-03-27"},
               data={"source": "synthetic", "interval": "60m", "dataset": "synthetic_60m", "price_basis": "last_trade"},
               statistics={"bootstrap_reps": 200, "permutations": 200, "seed": 1, "clusters": ["day", "week"], "alpha": 0.05},
               splits={"train": ["2025-01-01", "2026-01-31"], "validation": ["2026-02-01", "2026-02-28"], "test": ["2026-03-01", "2026-12-31"]})
    raw.update(over)
    p = tmp / f"{version}.yaml"
    p.write_text(yaml.safe_dump(raw, sort_keys=False))
    return p
