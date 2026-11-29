"""Market data ingestion for the Nitya Yoga engine. Prices are never fabricated, interpolated or forward-filled.

Sources (each documented in documentation/DATA_SOURCES.md):
  yahoo_chart                  Yahoo Finance chart API (query2.finance.yahoo.com/v8/finance/chart). GC=F is COMEX gold
                               futures, continuous front month; there is no spot XAUUSD on Yahoo. Intraday history is
                               limited by Yahoo: 60m for the last 730 days, 15m/5m for 60 days, 1m for 7 days per request.
                               Prices are last trades; no bid/ask; volume is the futures volume Yahoo reports (exchange
                               volume of the front contract), never used as spot volume.
  parent_csv_daily_settlement  The parent project's daily GC=F file (build/pdfref/backtest/gold_GC_F_daily_2000.csv,
                               Yahoo daily). The daily close is the COMEX settlement, observed at 13:30 ET: daily closes
                               sit closest to the 13:30-14:00 ET hourly prices (median 8 bp) and match no session-end bar.
                               Each day is stored as one point observation at 13:30 ET on its date.
  dukascopy                    Dukascopy public datafeed, minute candles per UTC day:
                               https://datafeed.dukascopy.com/datafeed/XAUUSD/YYYY/MM-1/DD/{BID,ASK}_candles_min_1.bi5,
                               LZMA-compressed big-endian records (uint32 seconds from 00:00 UTC, uint32 open, close, low,
                               high in points of 1/1000 USD, float32 volume). Implemented and unit-tested on the format;
                               the host refused connections from this environment, so it is unverified against live data.
  csv                          Any vendor file with a timestamp column (ISO 8601 with offset, or epoch seconds UTC) and
                               open/high/low/close, optionally bid/ask/volume. Limited to 512 MB.
"""
from __future__ import annotations

import csv
import dataclasses
import datetime as dt
import hashlib
import io
import json
import lzma
import math
import pathlib
import struct
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

from .config import ROOT
from .database import audit, now_utc

NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
RAW_DIR = ROOT / "build" / "nitya_yoga" / "raw"
PARENT_DAILY = ROOT / "build" / "pdfref" / "backtest" / "gold_GC_F_daily_2000.csv"
SETTLEMENT_ET = dt.time(13, 30)
MAX_CSV_BYTES = 512 * 1024 * 1024
YAHOO_INTERVAL_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "60m": 3600, "1d": 86400}
YAHOO_LOOKBACK_DAYS = {"1m": 7, "5m": 60, "15m": 60, "60m": 730}
DUKASCOPY_POINT = 1000.0


@dataclasses.dataclass
class Bars:
    """Columnar bars. ts_start/ts_end: epoch seconds UTC; bid/ask/volume NaN when not provided."""
    ts_start: np.ndarray
    ts_end: np.ndarray
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    bid: np.ndarray
    ask: np.ndarray
    volume: np.ndarray
    point_observations: bool = False          # True for daily settlements: only the close at ts_end is a timed price

    def __len__(self):
        return len(self.ts_start)

    def sha256(self) -> str:
        h = hashlib.sha256()
        for a in (self.ts_start, self.ts_end, self.open, self.high, self.low, self.close, self.bid, self.ask):
            h.update(np.ascontiguousarray(a).tobytes())
        return h.hexdigest()

    def slice(self, t0: float, t1: float) -> "Bars":
        m = (self.ts_start >= t0) & (self.ts_start < t1)
        return Bars(*(getattr(self, f)[m] for f in ("ts_start", "ts_end", "open", "high", "low", "close", "bid", "ask", "volume")),
                    point_observations=self.point_observations)


def _arr(rows, i, dtype=float):
    return np.array([r[i] if r[i] is not None else np.nan for r in rows], dtype=dtype)


def from_rows(rows, point_observations=False) -> Bars:
    """rows: (ts_start, ts_end, open, high, low, close, bid, ask, volume), sorted or not."""
    rows = sorted(rows, key=lambda r: r[0])
    return Bars(np.array([r[0] for r in rows], dtype=np.int64), np.array([r[1] for r in rows], dtype=np.int64),
                *(_arr(rows, i) for i in range(2, 9)), point_observations=point_observations)


# ------------------------------------------------------------------ fetching (network) and parsing (pure)
def _get(url: str, retries: int = 5) -> bytes:
    if not url.startswith("https://"):
        raise ValueError("only https downloads are allowed")
    delay = 2.0
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research)"})  # noqa: S310
            with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (https enforced above)
                return r.read()
        except urllib.error.HTTPError as ex:
            if ex.code in (429, 500, 502, 503) and attempt < retries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            raise
        except urllib.error.URLError:
            if attempt < retries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            raise
    raise RuntimeError("unreachable")


def save_raw(name: str, data: bytes) -> tuple[pathlib.Path, str]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(data).hexdigest()
    p = RAW_DIR / f"{name}_{digest[:16]}"
    if not p.exists():
        p.write_bytes(data)
    return p, digest


def yahoo_url(symbol: str, interval: str, start: dt.datetime | None = None, end: dt.datetime | None = None, range_: str | None = None) -> str:
    if interval not in YAHOO_INTERVAL_SECONDS:
        raise ValueError(f"unsupported Yahoo interval {interval}")
    base = f"https://query2.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(symbol)}?interval={interval}"
    if range_:
        return base + f"&range={range_}"
    return base + f"&period1={int(start.timestamp())}&period2={int(end.timestamp())}"


def parse_yahoo(raw: bytes, interval: str) -> tuple[list, int, dict]:
    """Rows from a Yahoo chart response; bars with a null close are dropped and counted, never filled."""
    j = json.loads(raw)
    res = (j.get("chart") or {}).get("result")
    if not res:
        raise ValueError(f"Yahoo returned no data: {(j.get('chart') or {}).get('error')}")
    r = res[0]
    ts = r.get("timestamp") or []
    q = r["indicators"]["quote"][0]
    step = YAHOO_INTERVAL_SECONDS[interval]
    rows, nulls = [], 0
    for i, t in enumerate(ts):
        c = q["close"][i]
        if c is None or not math.isfinite(c):
            nulls += 1
            continue
        nxt = next((ts[k] for k in range(i + 1, len(ts)) if q["close"][k] is not None), None)
        te = t + step if nxt is None else min(t + step, nxt)
        v = q.get("volume", [None] * len(ts))[i]
        rows.append((int(t), int(te), q["open"][i], q["high"][i], q["low"][i], float(c), None, None, None if v is None else float(v)))
    return rows, nulls, r.get("meta", {})


def parse_parent_daily(text: str) -> list:
    """The parent's daily file: one point observation per day at the 13:30 ET settlement."""
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        if not r.get("close"):
            continue
        d = dt.date.fromisoformat(r["date"])
        t = int(dt.datetime.combine(d, SETTLEMENT_ET, NY).timestamp())
        f = lambda k, r=r: float(r[k]) if r.get(k) not in (None, "") else None   # noqa: E731
        rows.append((t, t, f("open"), f("high"), f("low"), float(r["close"]), None, None, None))
    return rows


def dukascopy_url(symbol: str, day: dt.date, side: str) -> str:
    if side not in ("BID", "ASK"):
        raise ValueError("side must be BID or ASK")
    return f"https://datafeed.dukascopy.com/datafeed/{symbol}/{day.year:04d}/{day.month - 1:02d}/{day.day:02d}/{side}_candles_min_1.bi5"


def parse_dukascopy_candles(blob: bytes, day: dt.date, point: float = DUKASCOPY_POINT) -> list:
    """(epoch seconds, open, high, low, close, volume) per minute from one day's bi5 candle file."""
    if not blob:
        return []
    data = lzma.decompress(blob)
    if len(data) % 24:
        raise ValueError(f"bi5 candle payload of {len(data)} bytes is not a multiple of 24")
    base = int(dt.datetime.combine(day, dt.time(0), UTC).timestamp())
    out = []
    for off in range(0, len(data), 24):
        sec, o, c, lo, hi, vol = struct.unpack(">IIIIIf", data[off:off + 24])
        out.append((base + sec, o / point, hi / point, lo / point, c / point, float(vol)))
    return out


def combine_bid_ask(bid: list, ask: list) -> list:
    """Minute rows from bid and ask candles: OHLC are mid prices; bid/ask are the closing quotes."""
    a = {r[0]: r for r in ask}
    rows = []
    for t, o, h, l_, c, _v in bid:
        if t not in a:
            continue
        _, ao, ah, al, ac, av = a[t]
        rows.append((t, t + 60, (o + ao) / 2, (h + ah) / 2, (l_ + al) / 2, (c + ac) / 2, c, ac, None))
    return rows


def parse_csv(text: str) -> list:
    rd = csv.DictReader(io.StringIO(text))
    need = {"timestamp", "open", "high", "low", "close"}
    if not need <= set(rd.fieldnames or []):
        raise ValueError(f"CSV needs columns {sorted(need)}")
    rows = []
    for r in rd:
        ts = r["timestamp"].strip()
        if ts.replace(".", "", 1).isdigit():
            t = int(float(ts))
        else:
            x = dt.datetime.fromisoformat(ts)
            if x.tzinfo is None:
                raise ValueError(f"timestamp without a UTC offset: {ts!r}")
            t = int(x.timestamp())
        f = lambda k, r=r: float(r[k]) if r.get(k) not in (None, "") else None   # noqa: E731
        te = int(float(r["timestamp_end"])) if r.get("timestamp_end") else t
        rows.append((t, te, f("open"), f("high"), f("low"), float(r["close"]), f("bid"), f("ask"), f("volume")))
    return rows


# ------------------------------------------------------------------ storage (idempotent)
def ensure_source(conn, dataset, provider, symbol, interval, price_basis, notes="") -> int:
    r = conn.execute("SELECT source_id FROM market_data_sources WHERE dataset = ?", (dataset,)).fetchone()
    if r:
        return r[0]
    cur = conn.execute("INSERT INTO market_data_sources (dataset, provider, symbol, interval, price_basis, notes, created_utc) VALUES (?,?,?,?,?,?,?)",
                       (dataset, provider, symbol, interval, price_basis, notes, now_utc()))
    return cur.lastrowid


def store(conn, source_id: int, rows: list, raw_sha256: str, raw_path: str, nulls_dropped: int) -> dict:
    """Insert rows not already stored; an existing timestamp with different prices is counted as a conflict and kept as first stored."""
    cur = conn.execute("INSERT INTO market_data_imports (source_id, retrieved_utc, raw_sha256, raw_path, rows_seen, rows_inserted, rows_conflicting, "
                       "rows_null_dropped, first_ts, last_ts) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (source_id, now_utc(), raw_sha256, raw_path, len(rows), 0, 0, nulls_dropped,
                        min((r[0] for r in rows), default=None), max((r[0] for r in rows), default=None)))
    imp = cur.lastrowid
    ins = conflict = 0
    existing = {r[0]: r[1] for r in conn.execute("SELECT ts_start, close FROM market_data WHERE source_id = ?", (source_id,))}
    batch = []
    for r in rows:
        if r[0] in existing:
            if abs(existing[r[0]] - r[5]) > 1e-9:
                conflict += 1
            continue
        existing[r[0]] = r[5]
        batch.append((source_id, *r, imp))
        ins += 1
    conn.executemany("INSERT INTO market_data (source_id, ts_start, ts_end, open, high, low, close, bid, ask, volume, import_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)", batch)
    conn.execute("UPDATE market_data_imports SET rows_inserted = ?, rows_conflicting = ? WHERE import_id = ?", (ins, conflict, imp))
    audit(conn, "import_market_data", "market_data_source", source_id, dict(import_id=imp, inserted=ins, conflicting=conflict, nulls=nulls_dropped, raw=raw_sha256))
    conn.commit()
    return dict(import_id=imp, rows_seen=len(rows), inserted=ins, conflicting=conflict, null_dropped=nulls_dropped, raw_sha256=raw_sha256)


def load_bars(conn, dataset: str, t0: float | None = None, t1: float | None = None) -> tuple[Bars, dict]:
    src = conn.execute("SELECT * FROM market_data_sources WHERE dataset = ?", (dataset,)).fetchone()
    if not src:
        raise KeyError(f"dataset {dataset} not imported")
    q = "SELECT ts_start, ts_end, open, high, low, close, bid, ask, volume FROM market_data WHERE source_id = ?"
    args = [src["source_id"]]
    if t0 is not None:
        q += " AND ts_start >= ?"
        args.append(int(t0))
    if t1 is not None:
        q += " AND ts_start < ?"
        args.append(int(t1))
    rows = conn.execute(q + " ORDER BY ts_start", args).fetchall()
    bars = from_rows([tuple(r) for r in rows], point_observations=src["interval"] == "1d")
    return bars, dict(src)


# ------------------------------------------------------------------ import entry points
def import_yahoo(conn, symbol: str, interval: str, dataset: str, range_: str | None = None, start=None, end=None) -> dict:
    url = yahoo_url(symbol, interval, start, end, range_ or (f"{YAHOO_LOOKBACK_DAYS[interval]}d" if interval in YAHOO_LOOKBACK_DAYS and not start else None))
    raw = _get(url)
    path, digest = save_raw(f"yahoo_{symbol.replace('=', '')}_{interval}", raw)
    rows, nulls, meta = parse_yahoo(raw, interval)
    sid = ensure_source(conn, dataset, "Yahoo Finance chart API", symbol, interval, "last_trade",
                        f"{meta.get('fullExchangeName', '')} {meta.get('instrumentType', '')}; bars labelled at their start; no bid/ask")
    return store(conn, sid, rows, digest, str(path), nulls) | dict(dataset=dataset, source_id=sid)


def import_parent_daily(conn, dataset="gcf_daily_settlement", path: pathlib.Path = PARENT_DAILY) -> dict:
    raw = pathlib.Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    rows = parse_parent_daily(raw.decode())
    sid = ensure_source(conn, dataset, "Parent project file (Yahoo daily GC=F)", "GC=F", "1d", "settlement",
                        "one point per day at the 13:30 ET COMEX settlement; daily high/low are not timed")
    return store(conn, sid, rows, digest, str(path), 0) | dict(dataset=dataset, source_id=sid)


def import_csv(conn, path: str, dataset: str, provider: str, symbol: str, interval: str, price_basis: str) -> dict:
    p = pathlib.Path(path)
    if not p.is_file():
        raise FileNotFoundError(path)
    if p.stat().st_size > MAX_CSV_BYTES:
        raise ValueError(f"{p.name}: larger than {MAX_CSV_BYTES // 2**20} MB")
    raw = p.read_bytes()
    rows = parse_csv(raw.decode("utf-8-sig"))
    sid = ensure_source(conn, dataset, provider, symbol, interval, price_basis, f"imported from {p.name}")
    return store(conn, sid, rows, hashlib.sha256(raw).hexdigest(), str(p), 0) | dict(dataset=dataset, source_id=sid)


def import_dukascopy(conn, symbol: str, start: dt.date, end: dt.date, dataset: str) -> dict:
    sid = ensure_source(conn, dataset, "Dukascopy public datafeed", symbol, "1m", "bid_ask", "minute candles, mid OHLC, closing bid/ask")
    total = dict(inserted=0, conflicting=0, days=0, failed_days=[])
    d = start
    while d <= end:
        try:
            bid = parse_dukascopy_candles(_get(dukascopy_url(symbol, d, "BID")), d)
            ask = parse_dukascopy_candles(_get(dukascopy_url(symbol, d, "ASK")), d)
            r = store(conn, sid, combine_bid_ask(bid, ask), hashlib.sha256(repr((len(bid), len(ask), d)).encode()).hexdigest(), f"dukascopy:{d}", 0)
            total["inserted"] += r["inserted"]
            total["conflicting"] += r["conflicting"]
            total["days"] += 1
        except Exception as ex:                       # recorded, never filled
            total["failed_days"].append(f"{d}: {type(ex).__name__}: {ex}"[:200])
        d += dt.timedelta(days=1)
    return total | dict(dataset=dataset, source_id=sid)
