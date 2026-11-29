"""Nitya Yoga market data: parsers, idempotent storage, quality checks, session schedules."""
import datetime as dt
import json
import lzma
import struct
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from nitya_yoga import database as DB, market_data as MD, quality as Q, sessions as S

NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc


def test_parse_yahoo_drops_nulls_and_sets_bar_ends():
    raw = json.dumps({"chart": {"result": [{"meta": {}, "timestamp": [0, 3600, 7200, 9000],
                                            "indicators": {"quote": [{"open": [1, None, 3, 4], "high": [1, None, 3, 4], "low": [1, None, 3, 4],
                                                                      "close": [1.5, None, 3.5, 4.5], "volume": [10, None, 0, 5]}]}}]}}).encode()
    rows, nulls, _ = MD.parse_yahoo(raw, "60m")
    assert nulls == 1 and [r[0] for r in rows] == [0, 7200, 9000]
    assert rows[0][1] == 3600 and rows[1][1] == 9000          # end = next start when bars are closer than the interval
    assert rows[0][6] is None and rows[0][7] is None           # no bid/ask fabricated


def test_parent_daily_settlement_time_follows_dst():
    rows = MD.parse_parent_daily("date,open,high,low,close\n2026-01-15,1,2,0.5,1.5\n2026-07-15,1,2,0.5,1.6\n")
    assert dt.datetime.fromtimestamp(rows[0][0], NY).strftime("%H:%M %Z") == "13:30 EST"
    assert dt.datetime.fromtimestamp(rows[1][0], NY).strftime("%H:%M %Z") == "13:30 EDT"
    assert rows[0][0] == rows[0][1]                            # a point observation


def _bi5(records):
    return lzma.compress(b"".join(struct.pack(">IIIIIf", *r) for r in records), format=lzma.FORMAT_ALONE)


def test_dukascopy_candle_decoding_and_bid_ask_merge():
    day = dt.date(2015, 1, 5)
    bid = MD.parse_dukascopy_candles(_bi5([(0, 1180000, 1181000, 1179500, 1181500, 2.5), (60, 1181000, 1182000, 1180000, 1182500, 1.0)]), day)
    ask = MD.parse_dukascopy_candles(_bi5([(0, 1180300, 1181300, 1179800, 1181800, 2.5), (60, 1181300, 1182300, 1180300, 1182800, 1.0)]), day)
    base = int(dt.datetime(2015, 1, 5, tzinfo=UTC).timestamp())
    assert bid[0] == (base, 1180.0, 1181.5, 1179.5, 1181.0, 2.5)
    rows = MD.combine_bid_ask(bid, ask)
    assert rows[0][6] == 1181.0 and rows[0][7] == 1181.3 and abs(rows[0][5] - 1181.15) < 1e-9
    assert MD.dukascopy_url("XAUUSD", day, "BID").endswith("/XAUUSD/2015/00/05/BID_candles_min_1.bi5")   # month is zero-based
    with pytest.raises(ValueError):
        MD.parse_dukascopy_candles(lzma.compress(b"x" * 7, format=lzma.FORMAT_ALONE), day)


def test_csv_parser_requires_offsets_and_columns(tmp_path):
    with pytest.raises(ValueError):
        MD.parse_csv("timestamp,open,high,low,close\n2026-01-01T00:00:00,1,1,1,1\n")
    with pytest.raises(ValueError):
        MD.parse_csv("time,close\n1,1\n")
    rows = MD.parse_csv("timestamp,open,high,low,close,bid,ask\n2026-01-01T00:00:00+00:00,1,2,0.5,1.5,1.4,1.6\n")
    assert rows[0][6] == 1.4 and rows[0][8] is None


def test_csv_size_limit(tmp_path, monkeypatch):
    f = tmp_path / "big.csv"
    f.write_text("timestamp,open,high,low,close\n" + "1,1,1,1,1\n" * 50)
    monkeypatch.setattr(MD, "MAX_CSV_BYTES", 100)
    conn = DB.connect(tmp_path / "s.sqlite")
    DB.migrate(conn)
    with pytest.raises(ValueError):
        MD.import_csv(conn, str(f), "x_csv", "t", "X", "1m", "last_trade")


def test_store_is_idempotent_and_counts_conflicts(tmp_path):
    conn = DB.connect(tmp_path / "s.sqlite")
    DB.migrate(conn)
    sid = MD.ensure_source(conn, "d1", "test", "X", "60m", "last_trade")
    rows = [(0, 3600, 1, 1, 1, 1.0, None, None, None), (3600, 7200, 1, 1, 1, 2.0, None, None, None)]
    assert MD.store(conn, sid, rows, "a", "", 0)["inserted"] == 2
    again = MD.store(conn, sid, rows, "a", "", 0)
    assert again["inserted"] == 0 and again["conflicting"] == 0
    changed = MD.store(conn, sid, [(0, 3600, 1, 1, 1, 9.0, None, None, None)], "b", "", 0)
    assert changed["conflicting"] == 1
    bars, _ = MD.load_bars(conn, "d1")
    assert list(bars.close) == [1.0, 2.0]                       # the first stored value is kept; never overwritten silently
    assert conn.execute("SELECT COUNT(*) FROM audit_logs WHERE action = 'import_market_data'").fetchone()[0] == 3


def _bars(ts, close, o=None, hi=None, lo=None, bid=None, ask=None):
    n = len(ts)
    f = lambda v: np.array(v if v is not None else [np.nan] * n, float)   # noqa: E731
    ts = np.array(ts, np.int64)
    return MD.Bars(ts, ts + 3600, f(o if o is not None else close), f(hi if hi is not None else close), f(lo if lo is not None else close), f(close), f(bid), f(ask), f(None))


def test_quality_flags_without_altering():
    t0 = int(dt.datetime(2026, 1, 6, 15, tzinfo=UTC).timestamp())        # a Tuesday, COMEX open
    sat = int(dt.datetime(2026, 1, 10, 15, tzinfo=UTC).timestamp())
    ts = [t0, t0, t0 + 3600, t0 + 3 * 3600, t0 + 4 * 3600, t0 + 5 * 3600, sat]
    close = [100, 100, 101, 0, 102, 150, 103]
    b = _bars(ts, close, hi=[100, 100, 99, 0, 102, 150, 103])
    sch = S.Schedule("comex_globex_v1", dt.date(2026, 1, 1), dt.date(2026, 1, 31))
    r = Q.report(b, 3600, sch)
    c = {k: v["count"] for k, v in r["checks"].items()}
    assert c["duplicate_timestamps"] == 1 and c["invalid_ohlc"] >= 1 and c["zero_or_negative_price"] == 1
    assert c["bars_outside_session"] == 1 and c["missing_bars_in_session"] >= 1 and c["price_discontinuity"] >= 1
    assert r["status"] == "fail" and not r["bid_ask_available"] and len(b) == 7


def test_quality_bid_ask_checks():
    t0 = int(dt.datetime(2026, 1, 6, 15, tzinfo=UTC).timestamp())
    ts = [t0 + k * 3600 for k in range(6)]
    b = _bars(ts, [100] * 6, bid=[99.9, 99.9, np.nan, 99.9, 100.2, 99.9], ask=[100.1, 100.1, 100.1, 100.1, 100.1, 105])
    r = Q.report(b, 3600)
    assert r["checks"]["missing_bid_ask"]["count"] == 1 and r["checks"]["abnormal_spread"]["count"] == 2


def test_nyse_holidays_and_early_closes():
    assert dt.date(2021, 6, 18) not in S.us_holidays(2021) and dt.date(2022, 6, 20) in S.us_holidays(2022)   # Juneteenth from 2022 (observed Monday)
    assert S.us_holidays(2025)[dt.date(2025, 4, 18)] == "Good Friday" and dt.date(2025, 1, 9) in S.us_holidays(2025)
    assert dt.date(2021, 12, 31) not in S.us_holidays(2021)                 # Saturday New Year not observed on Friday
    assert dt.date(2026, 7, 3) in S.us_holidays(2026) and dt.date(2026, 7, 3) not in S.nyse_early_closes(2026)
    assert dt.date(2025, 7, 3) in S.nyse_early_closes(2025) and dt.date(2025, 11, 28) in S.nyse_early_closes(2025)
    nyse = S.Schedule("nyse_v1", dt.date(2025, 11, 1), dt.date(2025, 12, 31))
    w = [x for x in nyse.windows if x.session_date == dt.date(2025, 11, 28)][0]
    assert w.close_utc.astimezone(NY).strftime("%H:%M") == "13:00"


def test_comex_windows_dst_holidays_and_trading_time():
    c = S.Schedule("comex_globex_v1", dt.date(2025, 12, 15), dt.date(2026, 3, 20))
    by = {w.session_date: w for w in c.windows}
    assert dt.date(2025, 12, 25) not in by and dt.date(2026, 1, 1) not in by          # closed sessions
    assert by[dt.date(2026, 1, 19)].close_utc.astimezone(NY).strftime("%H:%M") == "14:30"   # MLK early halt
    assert by[dt.date(2025, 12, 24)].close_utc.astimezone(NY).strftime("%H:%M") == "13:45"
    assert by[dt.date(2026, 3, 6)].open_utc.astimezone(NY).strftime("%H:%M %Z") == "18:00 EST"
    assert by[dt.date(2026, 3, 9)].open_utc.astimezone(NY).strftime("%a %H:%M %Z") == "Sun 18:00 EDT"
    fri = dt.datetime(2026, 3, 6, 16, 30, tzinfo=NY)
    assert c.add_trading_hours(fri, 2).astimezone(NY) == dt.datetime(2026, 3, 8, 19, 30, tzinfo=NY)
    assert c.next_session_close(fri).astimezone(NY) == dt.datetime(2026, 3, 9, 17, 0, tzinfo=NY)
    assert not c.is_open(dt.datetime(2026, 3, 4, 17, 30, tzinfo=NY))                 # daily maintenance
