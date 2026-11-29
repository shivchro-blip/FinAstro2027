# Data sources, coverage and licensing

## What was investigated (29 Nov 2026, from this environment)

| Source | XAUUSD? | Result |
|---|---|---|
| Dukascopy public datafeed (`datafeed.dukascopy.com`) | Yes: 1-minute bid/ask candles, ticks | The network policy first refused it (403). After the host was added to the environment's allowed list, the TLS handshake was closed by the egress on every attempt, over both HTTPS and HTTP. **Unavailable here.** |
| stooq.com | Daily XAUUSD | Same TLS failure. **Unavailable here.** |
| histdata.com | 1-minute XAUUSD | Not reachable. **Unavailable here.** |
| Yahoo Finance chart API | **No spot XAUUSD** (`XAUUSD=X` "No data found") | GC=F (COMEX gold futures, continuous front month) is available: 60-minute bars for the last 730 days (from 9 Jul 2024), 15- and 5-minute bars for 60 days, 1-minute for 7 days. These are last-trade prices, without bid/ask |
| Parent project file `build/pdfref/backtest/gold_GC_F_daily_2000.csv` | GC=F daily | 2000-08-30 – 2026-11-27. The close is the COMEX settlement: it sits closest to 13:30–14:00 ET hourly prices (median 8 bp) and matches no session-end bar, so it is timed at 13:30 ET |

**Consequence.** The specified research configuration `research_v1` (XAUUSD, 1-minute, bid/ask) cannot be executed in this environment. Two derived configurations change only the data:
- **`research_v1_gcf_1d`:** daily settlements, covering all of 2015–2026 at daily resolution.
- **`research_v1_gcf_1h`:** hourly bars, covering 9 Jul 2024 – 27 Nov 2026, inside the final test period only.

GC=F stands in for XAUUSD in both. Futures track spot closely but differ by the cost of carry, and a continuous series jumps at contract rolls (flagged by the quality report, not removed).

**Running the full specification.** Where Dukascopy is reachable:

```
python -m nitya_yoga import dukascopy xauusd_dukascopy_1m --symbol XAUUSD --start 2015-01-01 --end 2026-11-28
python -m nitya_yoga run research_v1
```

The bi5 decoder follows Dukascopy's public format (LZMA; big-endian `uint32 seconds, open, close, low, high` in 1/1000 USD, then `float32 volume`; zero-based month in the URL). It is unit-tested on synthetic files but **has not been verified against live Dukascopy data here**: check a few days against Dukascopy's own charts first. Any vendor's minute file can also be loaded with `import csv` (timestamp with UTC offset, OHLC, optional bid/ask/volume).

## Normalisation and quality
- **Timestamps:** stored as UTC epoch seconds, bar start and end. Daily settlements are point observations.
- **Volume:** never fabricated; NULL unless provided. Yahoo's GC=F volume is the futures exchange volume, never treated as spot volume.
- **Missing data:** null Yahoo bars are dropped and counted, never filled (3,638 of the 60-minute response). Missing prices are never interpolated.
- **Quality report checks:** duplicates, missing in-session bars, invalid OHLC, zero/negative prices, bars outside session, off-grid bars, missing bid/ask, abnormal spreads, return outliers (8 robust SD; flagged, not removed), discontinuities over 1%, and coverage by year.

## Licensing (check before distributing anything)
- **Swiss Ephemeris / pyswisseph:** dual-licensed, AGPL-3.0 or the Swiss Ephemeris professional licence from Astrodienst. Distributing an application that includes it requires complying with one of the two.
- **Yahoo Finance data:** for personal research. Yahoo's terms restrict redistribution, so the price data is not committed (`build/nitya_yoga/` is git-ignored); only derived statistics are.
- **Dukascopy data:** governed by Dukascopy's terms of use; review them before downloading in bulk or redistributing.
- **astropy / ERFA:** BSD-3-Clause.
