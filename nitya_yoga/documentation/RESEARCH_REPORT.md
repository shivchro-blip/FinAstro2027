# Research report: do the FinAstrology11 Nitya Yoga classifications predict gold?

Sample validated runs (29 Nov 2026, code commit `0b63f06`; the exports are in `sample_runs/`, and the dashboard is `reports/nitya_yoga_dashboard.html`):

| Run | Configuration | Data | Period with data |
|---|---|---|---|
| `NY20261129T183347Z-3425dd0e` | research_v1_gcf_1d | GC=F daily COMEX settlements (13:30 ET), 2,997 rows | 2015-01-01 – 2026-11-27 (training, validation, test) |
| `NY20261129T183431Z-4aced7df` | research_v1_gcf_1h | GC=F 60-minute last trades (Yahoo), 13,745 rows | 2024-07-09 – 2026-11-27 (test period only) |

Hypothesis (frozen classification `finastrology11_v1`): Priti, Saubhagya and Shiva are bullish; Shukla, Siddhi, Dhriti, Atiganda and Vyaghata are bearish. The claim under test is 65–74% accuracy.

**Important limitation.** Spot XAUUSD minute bid/ask data could not be obtained in this environment (DATA_SOURCES.md). GC=F futures stand in for it, so returns are price-basis returns, not executable ones. The daily run cannot resolve horizons shorter than the gap between settlements: in it, H1–H24 all exit at the next settlement, and those rows are identical by construction.

## Astronomy (both runs, same calculation)
- 4,626 transitions; structural checks passed.
- All 4,626 independently re-solved with astropy/ERFA: maximum difference 19.2 s, mean 0.05 s.
- All 14 boundaries printed in the 2026 document match within 64 s.

## Directional accuracy, all eight yogas, COMEX session, threshold 0

| Run | Period | Horizon | Calls | Accuracy | Wilson 95% | Chance (same mix) | p (> 50%) | BH q |
|---|---|---|---|---|---|---|---|---|
| daily | all 2015–2026 | next settlement | 873 | 49.0% | 45.7–52.3% | 49.3% | 0.73 | 1.00 |
| daily | training 2015–2020 | next settlement | 450 | 49.3% | 44.7–53.9% | 49.5% | 0.63 | 1.00 |
| daily | validation 2021–2023 | next settlement | 216 | 50.5% | 43.9–57.1% | 49.4% | 0.47 | 1.00 |
| daily | final test 2024–2026 | next settlement | 207 | 46.9% | 40.2–53.7% | 48.7% | 0.84 | 1.00 |
| hourly | final test (Jul 2024 –) | H1 | 225 | 47.6% | 41.1–54.1% | 49.7% | 0.79 | 1.00 |
| hourly | final test | H24 | 226 | 46.0% | 39.6–52.5% | 48.8% | 0.90 | 1.00 |
| hourly | final test | full yoga | 224 | 46.4% | 40.0–53.0% | 48.9% | 0.87 | 1.00 |

- **Bullish vs bearish:**
  - Daily, all periods: bullish yogas 52.2% (n 324; chance 52.8%), bearish 47.2% (n 549; chance 47.2%).
  - Hourly test period, H24: bullish 49.4%, bearish 44.0%.
- **Individual yogas:** none passes Benjamini–Hochberg across the 3,872-test family (daily) or the 2,072-test family (hourly); the lowest q is 0.86. The strongest nominal results were:
  - Atiganda at T24 in the training period: 70% of 60, nominal p 0.001.
  - Bullish yogas at 24 NYSE trading hours: 58.1% of 320 (p 0.002 against 50%, but p 0.15 against chance).

  Both are exploratory and do not survive correction.
- **Regimes:** no regime reaches significance. The best is "sideways trend": 57.3% of 96 calls, p 0.09 nominal.

## Statistical tests (all eight yogas, COMEX)

| Run / period / horizon | Accuracy | Day-cluster bootstrap 95% | Permutation p: yoga labels | Permutation p: circular shift | HAC p (mean dir. return) |
|---|---|---|---|---|---|
| daily, all, next settlement | 48.8% | 45.4–52.1% | 0.63 | 0.61 | 0.83 |
| daily, test, next settlement | 46.6% | 39.7–53.4% | 0.71 | 0.71 | 0.90 |
| hourly, test, H24 | 46.0% | 39.4–52.2% | 0.77 | 0.76 | 0.34 |

Random lists of 3 bullish and 5 bearish yogas do as well as the claimed list 63–77% of the time.

## Comparison models (daily, all periods, next settlement; same observations)
The yoga list scored 48.8%. On the same days:

| Model | Accuracy | McNemar p vs the yogas |
|---|---|---|
| Always up | 52.8% | 0.15 |
| Previous-session momentum | 50.3% | 0.57 |
| SMA50 trend | 51.7% | 0.27 |
| Random 50/50 | 49.5% | 0.81 |

The yogas beat none of them.

## Simulated performance (assumed costs; price basis, not executable)
- **Daily, all periods, next settlement:** gross +2.1% over 851 non-overlapping trades (profit factor 1.02); −16.8% with the "typical" cost assumption. The same trades taken always long returned +63.9% gross.
- **Hourly, test period, H24:** gross +19.4% (profit factor 1.18, Sharpe 0.61, maximum drawdown 15.9%); same trades always long +7.6%.

  Directional accuracy on these trades was 46%: the gain came from a few large moves in one 2.4-year window. No test supports it, and the daily test-period result for the same years is −6.6%. It is not evidence of an edge.

## Conclusion
- **Bullish yogas:** at chance in every period and horizon tested.
- **Bearish yogas:** at chance.
- **Combined eight-yoga list:** not significant; accuracy 46–50% against about 49% chance.
- **The 65–74% claim:** not reproduced on gold. No horizon, session, period or regime comes close after correction, and the final test period (2024–2026) is slightly *below* chance.
- **Market conditions:** no regime shows a significant result.
- **Out-of-sample validation:** the hypothesis does not survive it.
- **Risk-adjusted performance:** none after assumed costs on the full record.

This is a negative result. It holds on futures prices at daily and hourly resolution. A minute-level XAUUSD bid/ask run (`research_v1`) remains to be executed where Dukascopy or another vendor is reachable; the engine is ready for it.
