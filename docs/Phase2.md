# Phase 2A and 2B | Research integrity

Baseline e173a0d. All combined, rule, table and downstream scores produced at that revision are historical only. Supersede affected measurements with the comparisons here. Keep the checked-in JSON, calendars and frozen forecasts intact. No threshold, shrinkage factor, planetary convention or forecast was tuned.

## Method and changed files

* tools/combined_probability.py previously selected and graded layers on the same dates. Freeze metals inputs using observations before January 2007, fit on 2007–09, select individual layers on 2010–12 by the existing positive skill rule, refit from 2007 through 2012, then validate from 2013 to September 23 2026. Refit on mature rows only before the final September 24–November 23 window. The cutoffs were chosen for chronological separation. No result determined a cutoff. All intervals exclude the next boundary. A five-session label starts from the prior close and matures at i+4. At each audited boundary four records per market previously crossed it. The fold now admits zero. The recent fit already purged those rows. Price data beyond the requested end cannot supply a label.
* tools/test_signal_table.py used metals data through November 2013 before grading in January 2013. It now exports a dated feature cutoff, rejects missing astronomy years and uses actual episode duration, exposed session year and complete outcomes only. Stale histories fail validation. tools/forward_daybyday.py and tools/november_review.py use the shared selection and purged rows, retaining historical report keys. Legacy narrative and secondary diagnostics remain archival. Published table labels are separate from retrospective selection.
* Full-sample index table and big-move screens are excluded from the evaluation and derived probability fits. S&P retains chart inputs. Sensex has no independent remaining layers, hence baseline-only probabilities and no directional calls. This deliberate restriction changes comparability. The general market event cache was absent. No fresh index rule backtest or full November/forward reports are claimed. Archived index rule performance remains unreliable.
* tools/backtest_gold.py fixes both metals. An instant needs five completed sessions. A day rule uses its session open and open-based reference. Ordinary spans use prior close, with the historical three-day and two-session minimum. All comparisons use the same market and exact session count, first exposed November year and inclusive ±0.5% decisive boundary. Selected benchmark horizons previously approximated 1,644 of 3,937 decisive gold events. Daily-net five-day observations now require all five sessions. tools/backtest_market.py checks both ends against each split and bounds reference returns to that fold.
* Section 34 A5/A6 previously tested the ingress itself. Apply five calendar months in New York wall time, clamping invalid days to month end. Retain the existing five-session instant test after onset. This horizon is a research convention, not a source promise. tools/big_move_analysis.py respects onset for new and archived events. finastro/pdfref/catalogue.py enforces B8 using the existing POOL definition of alone or contact by Mercury or Venus. Jupiter sign alone was insufficient.
* finastro/pdfref/engine.py and user_rules.py refine competing sign and paksha boundaries instead of sampling every minute. B8 also declares sign dependencies. Hourly endpoints alone missed four waxing contacts. Resolution remains 30 seconds. This does not guarantee detection below that resolution or for predicates without declared boundaries. No global change to node, drishti, Lahiri or timezone settings.
* tools/fetch_ephe.py pins upstream revision cae9ecd4b201544d85e411aced17660932514d43 because master drifted. All original SHA-256 digests match. Historical scoring and replay require Swiss files. tests/test_phase2.py checks splits, future mutation, stale histories, signal windows, day entries, delay, B8 and four missed hours against direct longitude calculations every 30 seconds. This is independent logic using the same ephemeris. The existing Astropy cross-check covers a separate sample.
* tools/phase2_replay.py replays archived directional events, subdividing the old B8 sign windows and adding only the four independently verified missing intervals. docs/phase2_rules.csv shows decisive counts and benchmarks for rules with new decisive observations. Old benchmarks are rounded. The replay does not regenerate every historical detector. docs/phase2_model.csv compares the archived and corrected all-eligible-layer results. Negative skill means worse than the training rate on squared probability error.

## Reproduction

Run in a disposable checkout with requirements, pytest and Astropy. Commands that generate reports rewrite working copies. Preserve the original snapshot for comparisons.

```bash
python tools/fetch_ephe.py
python -m pytest -q tests
python tools/phase2_replay.py > replay.csv
for y in $(seq 2000 2024); do python tools/build_year.py "$y"; done
python tools/test_signal_table.py
python tools/test_signal_table.py --metal silver
python tools/combined_probability.py 2026-11-23
```

Use the original metal event files for this comparison. The model rerun rebuilds label histories from those inputs, separate from the event replay. Later regenerated event catalogues can change these features. Metals history ends November 20, so the corrected final test stops there for metals. This holdout has been inspected before. It is a chronological replay, not independent prospective evidence. Overlapping outcomes and multiple comparisons limit inference. Assess true generalization only on future frozen observations. No U1–U4 optimization authorized.
