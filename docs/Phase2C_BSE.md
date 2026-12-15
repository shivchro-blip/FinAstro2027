# Sensex session reconciliation

The [evidence ledger](phase2c_bse_evidence.csv) assigns a source, assessment and action to every row of the [original difference list](phase2c_bse_dates.csv). The original comparison used exchange_calendars 4.13.4 XBOM through 4 December 2026. The integrated Yahoo ^BSESN file extends to 14 December 2026. This review covers the 35 flagged dates. A schedule and price feed can both miss the same session.

| Original mismatch | Count | Evidence and treatment |
|---|---:|---|
| Price only, Diwali | 6 | The 2017, 2018, 2021, 2022, 2024 and 2025 dates have evidence of Muhurat trading. Retain the observed bars. The 2018 and 2025 index notices are direct evidence. The others have contemporary reporting. |
| Price only, 14 Nov 2013 | 1 | Contemporary close 20,399.42 matches the bar. The next day was the observed Muharram closure. Keep the bar. |
| Price only, 26 Jan 2000 | 1 | All four prices exactly repeat Jan 25. A secondary series omits Jan 26. Flag as a likely duplicate before the study window. |
| XBOM only, 15 Nov 2013 | 1 | Muharram closure reported for BSE and NSE. No expected bar. |
| XBOM only, Saturdays | 2 | The index providers announced calculation on 20 Jan 2024 and Budget day 1 Feb 2025. The first notice predates timetable changes. Both are missing price bars. |
| XBOM only, Diwali | 7 | Six likely special-session omissions from 2005 to 2012. The 2012 mirrored exchange notice is schedule evidence. The Oct 2000 notice covers NSE only, so BSE participation remains unresolved. |
| XBOM only, other | 17 | Market reporting supports trading on 16 dates. Jan 1, 2003 has only a secondary close series. Treat as probable data gaps pending official confirmation. |

## Effect on interpretation

No historical prices were added, moved or deleted. An announcement confirms scheduling, not an OHLC bar. The index day-rule replay uses observed sessions. Regular-hours timing remains a proxy for special sessions without verified historical time boundaries. Do not infer an exact intraday entry on those dates. Do not backfill from a different exchange.

For each non-flat directional Sensex day event, compare its civil day through observed exit, inclusive, with the 26 XBOM-only dates other than the 2013 closure. **75 of 3,449** decided observations touch a possible gap. Separately, 19 observed entry-to-exit spans include one of the six price-only Muhurat dates. These are exposure counts. They cannot establish a corrected hit rate, and matching benchmark windows can also be affected. Verify complete bars and actual trading hours against official BSE historical records before replacing the archived series.
