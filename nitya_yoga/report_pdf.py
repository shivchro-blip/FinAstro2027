"""PDF research report of one run (reportlab): methodology, configuration, classification, data, quality, accuracy,
returns, statistical tests, out-of-sample results, limitations, configuration version, run ID and generation time."""
from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

LIMITATIONS = [
    "Instrument: GC=F (COMEX gold futures, continuous front month) stands in for spot XAUUSD; minute-level XAUUSD bid/ask could not be "
    "obtained in this environment (Dukascopy and stooq refused the connection; Yahoo has no spot XAUUSD).",
    "Prices are last trades (hourly) or settlements (daily): returns are price-basis returns, not executable returns; there is no bid/ask.",
    "Continuous futures roll between contracts; roll gaps are flagged in the data-quality report, not removed.",
    "Hourly data exists only from July 2024 (Yahoo keeps 730 days), so the hourly run covers part of the final test period only.",
    "At daily resolution, horizons shorter than the gap to the next settlement collapse to the next settlement (identical rows).",
    "COMEX holiday hours are a documented approximation (comex_globex_v1); actual bar availability decides executable prices.",
    "Cost scenarios are assumptions, not measured execution costs.",
]


def _p(x, d=3):
    return "-" if x is None else (f"{x:.{d}g}" if isinstance(x, float) else str(x))


def build(results: dict, path, stamp: str):
    ss = getSampleStyleSheet()
    H, B = ss["Heading2"], ss["BodyText"]
    B.fontSize = 8.5
    B.leading = 11
    prov = results["provenance"]
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Nitya Yoga research run {results['run_id']}")
    st = []

    def para(t, style=B):
        st.append(Paragraph(t, style))

    def table(rows, widths=None):
        t = Table(rows, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 7), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8ecf2")),
                               ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c0c6d0")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        st.append(t)
        st.append(Spacer(1, 4))

    para(f"Nitya Yoga Research Engine - research run {results['run_id']}", ss["Title"])
    para(f"Generated {stamp} (UTC). Configuration {prov['config_version']} (hash {prov['config_hash'][:16]}), classification "
         f"{prov['classification_version']}, code {prov['git_commit'][:20]}, software {prov['software_version']}. Research and education only.")
    para("1. Research methodology", H)
    para("Each Nitya Yoga interval is a prediction: bullish yogas (Priti, Saubhagya, Shiva) call gold up, bearish yogas (Atiganda, Dhriti, Vyaghata, Siddhi, "
         "Shukla) call it down, the 19 others make no call. Entry is the first executable price at or after the yoga starts (inside the session; ineligible if "
         "the market is closed for the whole yoga); exits follow elapsed-hour, trading-hour, full-yoga and next-session rules. Accuracy = correct / (correct + "
         "incorrect) at the configured threshold; chance is the accuracy of calls with the same bullish/bearish mix given how often gold rose in the same rows.")
    para("2. Calculation methodology", H)
    para("Swiss Ephemeris (JPL-based files), geocentric apparent Sun and Moon, sidereal Lahiri (applied once; identity sidereal = tropical - ayanamsa checked "
         "on every interval). Yoga = floor(((Sun + Moon) mod 360) / 13 deg 20') + 1. Transitions found on an unwrapped 2-hour grid and solved by bisection "
         "to under 0.01 s.")
    para("3. Astrology configuration", H)
    para(str(results["provenance"]["ephemeris"]))
    para("4. Yoga classification (frozen, finastrology11_v1)", H)
    para("BULLISH: Priti (2), Saubhagya (4), Shiva (20). BEARISH: Atiganda (6), Dhriti (8), Vyaghata (13), Siddhi (16), Shukla (24). NEUTRAL: the other 19.")
    para("5. Data sources and 6. historical coverage", H)
    d = prov["data"]
    para(f"{d['provider']}: {d['symbol']} {d['interval']} ({d['price_basis']}), {d['rows']} rows, {d['first']} to {d['last']}, SHA-256 {d['sha256'][:16]}. "
         f"Regimes from {prov['regime_data']['dataset']} ({prov['regime_data']['rows']} daily settlements). Period {prov['period'][0]} to {prov['period'][1]}.")
    cov = results["coverage"]
    para(f"Intervals {cov['intervals']}, observations {cov['observations']}, eligible {cov['eligible']}. Exclusions: " +
         "; ".join(f"{k}: {v}" for k, v in cov["reasons"].items()))
    para("7. Data quality", H)
    for sess, rep in results["data_quality"].items():
        para(f"{sess}: status {rep['status']}; " + "; ".join(f"{k} {v['count']}" for k, v in rep["checks"].items()))
    v = results["astronomy_validation"]
    para(f"Astronomical validation: {v['status']}. " + str(v["summary"]))
    para("8. Accuracy statistics (threshold 0, all periods)", H)
    rows = [["Session", "Horizon", "Group", "Obs.", "Correct", "Accuracy %", "Wilson 95%", "Chance %", "p (>50%)", "p vs chance", "BH q"]]
    for r in results["accuracy"]:
        if r["split"] == "all" and r["threshold_pct"] == 0 and r["group"] != "NEUTRAL" and r["horizon"] in ("H1", "H4", "H24", "T24", "FULL", "NEXT"):
            rows.append([r["session"].split("_")[0], r["horizon"], r["group"], r["observations"], r.get("correct"), _p(r.get("accuracy_pct"), 4),
                         _p(r.get("wilson95_pct")), _p(r.get("chance_same_mix_pct"), 4), _p(r.get("p_binom_gt50")), _p(r.get("p_vs_chance_two_sided")), _p(r.get("p_bh"))])
    table(rows[:120])
    para("9. Return statistics", H)
    rows = [["Session", "Horizon", "Group", "Mean dir. %", "Median dir. %", "Mean raw %", "SD raw %", "Max gain %", "Max loss %", "MFE %", "MAE %"]]
    for r in results["accuracy"]:
        if r["split"] == "all" and r["threshold_pct"] == 0 and r["group"] in ("ALL8", "BULLISH", "BEARISH") and r["horizon"] in ("H1", "H24", "NEXT") and r.get("observations"):
            rows.append([r["session"].split("_")[0], r["horizon"], r["group"]] + [_p(r.get(k)) for k in ("mean_directional_return_pct", "median_directional_return_pct",
                         "mean_raw_return_pct", "sd_raw_return_pct", "max_gain_pct", "max_loss_pct", "mean_mfe_pct", "mean_mae_pct")])
    table(rows)
    para("10. Statistical tests (all eight yogas)", H)
    rows = [["Split", "Session", "Horizon", "n", "Acc %", "Binomial p", "Boot day CI", "Perm. labels p", "Perm. shift p", "HAC p", "BH q", "Holm"]]
    for t in results["primary_tests"]:
        if "accuracy_pct" in t:
            rows.append([t["split"], t["session"].split("_")[0], t["horizon"], t["decided"], t["accuracy_pct"], _p(t["p_binom_gt50"]),
                         _p([round(x * 100, 1) for x in t["bootstrap_day"]["ci95"]]), _p(t["permutation_label_mapping"]["p_one_sided"]),
                         _p(t["permutation_circular_shift"]["p_one_sided"]), _p(t["hac_mean_directional_return"].get("p_two_sided")), _p(t.get("p_bh")), _p(t.get("p_holm"))])
    table(rows)
    para("11. Out-of-sample results (final test period)", H)
    rows = [["Session", "Horizon", "Group", "Obs.", "Accuracy %", "Chance %", "p (>50%)", "p vs chance"]]
    for r in results["accuracy"]:
        if r["split"] == "test" and r["threshold_pct"] == 0 and r["group"] in ("ALL8", "BULLISH", "BEARISH") and r["horizon"] in ("H1", "H24", "T24", "NEXT"):
            rows.append([r["session"].split("_")[0], r["horizon"], r["group"], r["observations"], _p(r.get("accuracy_pct"), 4), _p(r.get("chance_same_mix_pct"), 4),
                         _p(r.get("p_binom_gt50")), _p(r.get("p_vs_chance_two_sided"))])
    table(rows)
    para("Simulated performance (assumed costs; price-basis returns, not executable)", H)
    rows = [["Split", "Session", "Horizon", "Costs", "Trades", "Net %", "Profit factor", "Max DD %", "Sharpe"]]
    for r in results["performance"]:
        if r["horizon"] in ("H24", "NEXT", "T24"):
            rows.append([r["split"], r["session"].split("_")[0], r["horizon"], r["cost_scenario"], r["trades"], _p(r["net_return_pct"]), _p(r["profit_factor"]),
                         _p(r["max_drawdown_pct"]), _p(r["sharpe"])])
    table(rows)
    para("12. Limitations", H)
    for x in LIMITATIONS:
        para("- " + x)
    para("13. Research configuration version", H)
    para(f"{prov['config_version']} / {prov['config_hash']} / classification {prov['classification_version']} / seed {prov['seed']} / run {results['run_id']}")
    doc.build(st)
