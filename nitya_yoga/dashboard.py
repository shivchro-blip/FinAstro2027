"""Static research dashboard for one or more completed runs (self-contained HTML, no server, no trading controls).

Pages: Overview (run, instrument, configuration, data source, status, summary cards), Yoga performance (sortable,
filterable), Historical Yoga calendar (month and year views, every transition in New York time, session overlap),
Price overlay (daily / hourly / 15-minute / 5-minute, yoga bands and transition markers, entry/exit points), Statistics
(by yoga, year, horizon, regime; bootstrap and permutation distributions; out-of-sample; comparison models; simulated
performance), Data quality, Configuration. Every number shown is read from the runs' stored results; with no completed
run the page shows a pending state. All embedded text is escaped.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

from . import config as C, database as DB, market_data as MD, runs
from .sessions import Schedule

DEFAULT_OUT = C.ROOT / "build" / "nitya_yoga" / "nitya_yoga_dashboard.html"
KEEP_ACC = ("split", "session", "horizon", "group", "threshold_pct", "observations", "correct", "incorrect", "neutral_outcomes", "excluded", "coverage_pct",
            "accuracy_pct", "wilson95_pct", "p_binom_gt50", "p_bh", "p_holm", "chance_same_mix_pct", "p_vs_chance_two_sided", "mean_directional_return_pct",
            "median_directional_return_pct", "mean_raw_return_pct", "up_share_pct", "bullish_calls", "bearish_calls", "mean_mfe_pct", "mean_mae_pct")
YOGA_NUM = {n: i for i, n in enumerate(C.YOGA_SEQUENCE, 1)}
CLASS_CODE = {"BULLISH": "B", "BEARISH": "R", "NEUTRAL": "N"}       # page codes (BULLISH and BEARISH share a first letter)


def _overlap(a, b, windows_idx, sch):
    tot = 0.0
    for w in sch.windows[windows_idx[0]:windows_idx[1]]:
        lo, hi = max(a, w.open_utc), min(b, w.close_utc)
        if hi > lo:
            tot += (hi - lo).total_seconds()
    return round(tot / 3600, 2)


def _series(conn, dataset, step=1):
    try:
        b, src = MD.load_bars(conn, dataset)
    except KeyError:
        return None
    t = b.ts_end if b.point_observations else b.ts_start
    return dict(dataset=dataset, interval=src["interval"], basis=src["price_basis"], t=[int(x) for x in t[::step]], c=[round(float(x), 2) for x in b.close[::step]])


KEEP_DIM = ("session", "horizon", "dimension", "value", "group", "correct", "incorrect", "accuracy_pct", "wilson95_pct", "chance_same_mix_pct",
            "mean_directional_return_pct", "p_binom_gt50")


def _round(o):
    """Four significant digits for every float: the page shows two decimals at most."""
    if isinstance(o, float):
        return float(f"{o:.4g}")
    if isinstance(o, dict):
        return {k: _round(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_round(v) for v in o]
    return o


def _pack(rows):
    cols = list(dict.fromkeys(k for r in rows for k in r))
    return dict(cols=cols, rows=[[r.get(c) for c in cols] for r in rows])


def _perf(rows):
    out = []
    for p in rows:
        q = dict(p)
        if not (p["split"] == "all" and p["cost_scenario"] == "none"):
            q.pop("equity_curve", None)
        out.append(q)
    return out


def collect(run_ids: list[str], db_path=None, runs_dir=None) -> dict:
    conn = DB.connect(db_path or DB.DEFAULT_DB)
    runs_dir = runs_dir or runs.RUNS_DIR
    data = dict(generated_utc=DB.now_utc(), runs=[], intervals=[], series={})
    cs_done = set()
    for rid in run_ids:
        r = runs.load_results(rid, runs_dir)
        prov = r["provenance"]
        row = conn.execute("SELECT status, created_utc, finished_utc FROM research_runs WHERE run_id = ?", (rid,)).fetchone()
        obs = []
        import gzip
        import csv
        with gzip.open(runs_dir / rid / "observations.csv.gz", "rt", encoding="utf-8") as fh:
            for o in csv.DictReader(fh):
                if o["eligible"] == "1" and o["direction"] != "0" and o["horizon"] in ("H1", "H24", "FULL", "NEXT"):
                    obs.append([o["session"][:4], o["horizon"], o["yoga_number"], o["entry_utc"], float(o["entry_price"]), o["exit_utc"], float(o["exit_price"]), o["outcome"]])
        data["runs"].append(dict(run_id=rid, status=row["status"] if row else "unknown", created=prov["created_utc"], finished=row["finished_utc"] if row else None,
                                 provenance=prov, coverage=r["coverage"], timing=r["timing"], validation=r["astronomy_validation"], quality=r["data_quality"],
                                 accuracy=_pack([{k: a.get(k) for k in KEEP_ACC if k in a} for a in r["accuracy"]]), tests=r["primary_tests"], performance=_perf(r["performance"]),
                                 benchmarks=r["benchmarks"], dimensions={k: _pack([{f: d.get(f) for f in KEEP_DIM} for d in v]) for k, v in r["dimensions"].items()},
                                 distributions=r.get("distributions", []), family=r["multiple_testing_family_size"],
                                 observations=obs, config=json.loads(conn.execute("SELECT content_json FROM research_configurations WHERE config_version = ?",
                                                                                  (prov["config_version"],)).fetchone()[0])))
        if prov["calc_set"] not in cs_done:
            cs_done.add(prov["calc_set"])
            ivs = conn.execute("SELECT start_utc, end_utc, yoga_number, classification FROM yoga_intervals WHERE calc_set = ? ORDER BY start_utc", (prov["calc_set"],)).fetchall()
            a = dt.date.fromisoformat(prov["period"][0])
            b = dt.date.fromisoformat(prov["period"][1])
            schs = {v: Schedule(v, a, b) for v in ("comex_globex_v1", "nyse_v1")}
            for s_, e_, n, cl in ivs:
                s, e = dt.datetime.fromisoformat(s_), dt.datetime.fromisoformat(e_)
                ov = []
                for sch in schs.values():
                    i0 = max(0, (sch.window_index(s) or 0) - 2)
                    ov.append(_overlap(s, e, (i0, i0 + 6), sch))
                data["intervals"].append([int(s.timestamp()), int(e.timestamp()), n, CLASS_CODE[cl], ov[0], ov[1]])
    for ds, step in (("gcf_daily_settlement", 1), ("gcf_yahoo_60m", 1), ("gcf_yahoo_15m", 1), ("gcf_yahoo_5m", 1)):
        s = _series(conn, ds, step)
        if s:
            data["series"][s["interval"]] = s
    data["yogas"] = list(C.YOGA_SEQUENCE)
    return data


CSS = """:root{color-scheme:light;--bg:#fff;--fg:#1d232b;--mut:#5b6573;--line:#d5dbe3;--card:#f5f7fa;--up:#11804a;--dn:#c0352b;--nt:#7a8595;--acc:#2456c9;--band-up:rgba(17,128,74,.13);--band-dn:rgba(192,53,43,.13);--band-nt:rgba(122,133,149,.07)}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){color-scheme:dark;--bg:#12161c;--fg:#e4e8ee;--mut:#9aa5b4;--line:#2c343f;--card:#1a2029;--up:#3fbf7a;--dn:#ef6a5f;--nt:#8d97a6;--acc:#7aa2ff;--band-up:rgba(63,191,122,.16);--band-dn:rgba(239,106,95,.16);--band-nt:rgba(141,151,166,.08)}}
:root[data-theme=dark]{color-scheme:dark;--bg:#12161c;--fg:#e4e8ee;--mut:#9aa5b4;--line:#2c343f;--card:#1a2029;--up:#3fbf7a;--dn:#ef6a5f;--nt:#8d97a6;--acc:#7aa2ff;--band-up:rgba(63,191,122,.16);--band-dn:rgba(239,106,95,.16);--band-nt:rgba(141,151,166,.08)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:8px 16px;display:flex;gap:6px;flex-wrap:wrap;align-items:center}
header b{margin-right:10px}nav button,.ctl button{background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:5px 10px;cursor:pointer;font:inherit}
nav button.on{border-color:var(--acc);color:var(--acc)}main{max-width:1280px;margin:0 auto;padding:12px 16px 60px}section{display:none}section.on{display:block}
h1{font-size:20px;margin:6px 0}h2{font-size:17px;margin:20px 0 8px}h3{font-size:14px;margin:14px 0 6px}.mut{color:var(--mut)}.s{font-size:12px;color:var(--mut)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px}.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px}
.card .v{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums}.card .k{font-size:12px;color:var(--mut)}
.warn{border-left:4px solid #d4a017;background:var(--card);padding:8px 12px;border-radius:6px;margin:8px 0}.pending{border-left:4px solid var(--nt)}
.ctl{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0}select,input{background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:4px 6px;font:inherit}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{border-bottom:1px solid var(--line);padding:5px 7px;text-align:left;vertical-align:top}
th{background:var(--card);position:sticky;top:0;cursor:pointer;white-space:nowrap}td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.chip{display:inline-block;padding:0 7px;border-radius:9px;font-size:12px;border:1px solid var(--line)}.B{color:var(--up)}.R{color:var(--dn)}.N{color:var(--nt)}
.cal{display:grid;grid-template-columns:repeat(7,1fr);gap:4px}.day{border:1px solid var(--line);border-radius:6px;padding:4px;min-height:84px;font-size:12px;background:var(--card)}
.day .d{font-weight:600}.yi{display:block;cursor:pointer;border-radius:4px;padding:1px 3px;margin:1px 0}.yi:hover{outline:1px solid var(--acc)}
.year{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}.mini{display:grid;grid-template-columns:repeat(7,1fr);gap:2px}.mini span{height:16px;border-radius:2px}
svg{width:100%;height:auto;display:block}svg text{fill:var(--mut);font-size:11px}#detail{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px;margin-top:8px}
select{max-width:100%}.ctl label{max-width:100%;display:flex;gap:4px;align-items:center;flex-wrap:wrap}td,pre,p{overflow-wrap:anywhere}
@media (max-width:640px){header{position:static}.cal{grid-template-columns:repeat(2,1fr)}.day{min-height:0}main{padding:10px 12px 40px}}"""


JS = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const unpack = t => t.rows.map(r => Object.fromEntries(t.cols.map((c, i) => [c, r[i]])));
D.runs.forEach(r => { r.accuracy = unpack(r.accuracy); for (const k in r.dimensions) r.dimensions[k] = unpack(r.dimensions[k]); });
const $ = s => document.querySelector(s), esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const NY = new Intl.DateTimeFormat('en-US', {timeZone:'America/New_York', year:'numeric', month:'short', day:'2-digit', hour:'2-digit', minute:'2-digit', hour12:false, timeZoneName:'short'});
const nyParts = t => Object.fromEntries(new Intl.DateTimeFormat('en-US', {timeZone:'America/New_York', year:'numeric', month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', hour12:false}).formatToParts(new Date(t*1000)).map(p => [p.type, p.value]));
const fmt = t => NY.format(new Date(t*1000));
const pct = v => v == null ? '–' : (+v).toFixed(2) + '%', num = (v, d=3) => v == null ? '–' : (Math.abs(v) < 1e-3 && v !== 0 ? (+v).toExponential(2) : (+v).toFixed(d));
const cls = c => c === 'B' || c === 'BULLISH' ? 'B' : c === 'R' || c === 'BEARISH' ? 'R' : 'N';
function show(id){ document.querySelectorAll('section').forEach(s => s.classList.toggle('on', s.id === id)); document.querySelectorAll('nav button').forEach(b => b.classList.toggle('on', b.dataset.p === id)); try{ history.replaceState(null, '', '#' + id) }catch(e){} }
document.querySelectorAll('nav button').forEach(b => b.onclick = () => show(b.dataset.p));
$('#theme').onclick = () => { const r = document.documentElement; r.dataset.theme = r.dataset.theme === 'dark' ? 'light' : 'dark' };
function opts(sel, vals, labels){ sel.innerHTML = vals.map((v, i) => `<option value="${esc(v)}">${esc(labels ? labels[i] : v)}</option>`).join('') }
const R = () => D.runs[+$('#run').value];
// ---------------- controls
if (!D.runs.length){ document.querySelectorAll('section').forEach(s => s.innerHTML = '<div class="warn pending">No completed research run yet: results will appear here after the first successful backtest.</div>'); }
else {
opts($('#run'), D.runs.map((r, i) => i), D.runs.map(r => r.provenance.config_version + ' · ' + r.run_id));
function fill(){ const r = R(); const ss = [...new Set(r.accuracy.map(a => a.session))], hz = [...new Set(r.accuracy.map(a => a.horizon))], th = [...new Set(r.accuracy.map(a => a.threshold_pct))];
  opts($('#sess'), ss); opts($('#hz'), hz); opts($('#th'), th); opts($('#split'), ['all','train','validation','test']); if (hz.includes('NEXT')) $('#hz').value = 'NEXT'; render(); }
['#sess','#hz','#th','#split'].forEach(s => $(s).onchange = render); $('#run').onchange = fill;
function sel(){ return {s:$('#sess').value, h:$('#hz').value, t:+$('#th').value, p:$('#split').value} }
function rows(g){ const q = sel(); return R().accuracy.filter(a => a.session === q.s && a.horizon === q.h && a.split === q.p && (a.group === 'NEUTRAL' || a.threshold_pct === q.t) && (!g || a.group === g)) }
function render(){ overview(); yogaTable(); stats(); quality(); config(); chart(); }
function overview(){ const r = R(), p = r.provenance, a = rows('ALL8')[0] || {}, b = rows('BULLISH')[0] || {}, be = rows('BEARISH')[0] || {}, q = sel();
  const perf = r.performance.find(x => x.split === q.p && x.session === q.s && x.horizon === q.h && x.cost_scenario === 'none');
  const t = r.tests.find(x => x.split === q.p && x.session === q.s && x.horizon === q.h);
  const proxy = p.instrument.proxy_for ? `<div class="warn"><b>Proxy instrument:</b> ${esc(p.instrument.symbol)} (${esc(p.instrument.asset)}) stands in for ${esc(p.instrument.proxy_for)}. Prices are ${esc(p.data.price_basis)}; returns are price-basis returns, not executable bid/ask returns.</div>` : '';
  $('#ovc').innerHTML = `<h1>Financial Astrology – Nitya Yoga Research Engine</h1><p class="mut">Research and historical backtesting only. No trading functions.</p>${proxy}
  <div class="wrap"><table><tbody>
  <tr><td>Run</td><td>${esc(r.run_id)} · ${esc(r.status)} · created ${esc(r.created)} · finished ${esc(r.finished)}</td></tr>
  <tr><td>Instrument</td><td>${esc(p.instrument.symbol)} – ${esc(p.instrument.asset)}</td></tr>
  <tr><td>Research period</td><td>${esc(p.period[0])} to ${esc(p.period[1])}; data ${esc(p.data.first)} to ${esc(p.data.last)} (${esc(p.data.rows)} rows, SHA-256 ${esc(p.data.sha256.slice(0,16))}…)</td></tr>
  <tr><td>Astrology</td><td>Vedic sidereal, Lahiri (Chitrapaksha), geocentric apparent; ${esc(p.ephemeris.library)} ${esc(p.ephemeris.swisseph_version)}; classification ${esc(p.classification_version)}</td></tr>
  <tr><td>Data source</td><td>${esc(p.data.provider)} · ${esc(p.data.symbol)} ${esc(p.data.interval)}</td></tr>
  <tr><td>Configuration</td><td>${esc(p.config_version)} (hash ${esc(p.config_hash.slice(0,16))}…), code ${esc(p.git_commit.slice(0,12))}, seed ${esc(p.seed)}</td></tr>
  <tr><td>Calculation validation</td><td><b>${esc(r.validation.status)}</b>: ${esc(r.validation.summary.transitions_calculated)} transitions, ${esc(r.validation.summary.independently_verified)} independently verified, max ${esc(r.validation.summary.max_timestamp_diff_s)} s</td></tr>
  <tr><td>Data quality</td><td>${Object.entries(r.quality).map(([k, v]) => esc(k) + ': ' + esc(v.status)).join(' · ')}</td></tr>
  <tr><td>Coverage</td><td>${esc(r.coverage.eligible)} eligible of ${esc(r.coverage.observations)} observations (${esc(r.coverage.intervals)} intervals × horizons × 2 sessions)</td></tr></tbody></table></div>
  <h2>${esc(q.s)} · ${esc(q.h)} · ${esc(q.p)} · threshold ${esc(q.t)}%</h2><div class="cards">
  ${card('Overall accuracy (8 yogas)', pct(a.accuracy_pct), `n ${a.correct + a.incorrect || 0} · chance ${pct(a.chance_same_mix_pct)}`)}
  ${card('Bullish accuracy', pct(b.accuracy_pct), `n ${(b.correct||0) + (b.incorrect||0)}`)}${card('Bearish accuracy', pct(be.accuracy_pct), `n ${(be.correct||0) + (be.incorrect||0)}`)}
  ${card('Observations', a.observations ?? '–', `excluded ${a.excluded ?? '–'} · coverage ${pct(a.coverage_pct)}`)}${card('Correct / incorrect', (a.correct ?? '–') + ' / ' + (a.incorrect ?? '–'), `neutral outcomes ${a.neutral_outcomes ?? '–'}`)}
  ${card('Mean directional return', pct(a.mean_directional_return_pct), 'per call, price basis')}${card('Profit factor (no costs)', perf ? num(perf.profit_factor, 2) : '–', perf ? perf.trades + ' non-overlapping trades' : 'not enough trades')}
  ${card('Significance', a.p_binom_gt50 != null ? 'p ' + num(a.p_binom_gt50) : '–', `BH q ${num(a.p_bh)} · vs chance p ${num(a.p_vs_chance_two_sided)}`)}
  ${t && t.permutation_label_mapping ? card('Permutation p (yoga labels)', num(t.permutation_label_mapping.p_one_sided), 'random 3+5 yoga lists') : ''}</div>
  <p class="s">Accuracy = correct ÷ (correct + incorrect). “Chance” is what calls with the same bullish/bearish mix would score given how often gold rose in the same rows; 50% is the specification's baseline. A result counts only if it beats chance after correction for the ${esc(r.family)} tests in the family.</p>`; }
function card(k, v, s){ return `<div class="card"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>` }
let sortKey = null, sortDir = 1;
function yogaTable(){ const order = ['ALL8','BULLISH','BEARISH','Priti','Saubhagya','Shiva','Atiganda','Dhriti','Vyaghata','Siddhi','Shukla','NEUTRAL'];
  let rs = rows().filter(a => order.includes(a.group)); const f = $('#yf').value; if (f) rs = rs.filter(a => a.group === f || (f === 'B' && ['Priti','Saubhagya','Shiva','BULLISH'].includes(a.group)) || (f === 'R' && ['Atiganda','Dhriti','Vyaghata','Siddhi','Shukla','BEARISH'].includes(a.group)));
  rs.sort((x, y) => sortKey ? ((x[sortKey] ?? -1e9) > (y[sortKey] ?? -1e9) ? 1 : -1) * sortDir : order.indexOf(x.group) - order.indexOf(y.group));
  const cols = [['group','Yoga / group'],['num','No.'],['cls','Class'],['observations','Obs.'],['correct','Correct'],['incorrect','Incorrect'],['accuracy_pct','Accuracy'],['wilson95_pct','Wilson 95%'],['chance_same_mix_pct','Chance'],['mean_directional_return_pct','Mean dir. ret.'],['median_directional_return_pct','Median dir. ret.'],['p_binom_gt50','p (>50%)'],['p_bh','BH q'],['p_holm','Holm']];
  const nm = g => D.yogas.indexOf(g) + 1 || '', cl = g => ['Priti','Saubhagya','Shiva','BULLISH'].includes(g) ? 'BULLISH' : ['Atiganda','Dhriti','Vyaghata','Siddhi','Shukla','BEARISH'].includes(g) ? 'BEARISH' : g === 'ALL8' ? 'both' : 'NEUTRAL';
  $('#yt').innerHTML = '<thead><tr>' + cols.map(c => `<th data-k="${c[0]}">${esc(c[1])}</th>`).join('') + '</tr></thead><tbody>' + rs.map(a => `<tr><td><b>${esc(a.group)}</b></td><td class="n">${nm(a.group)}</td><td><span class="chip ${cls(cl(a.group))}">${esc(cl(a.group))}</span></td>
  <td class="n">${esc(a.observations)}</td><td class="n">${esc(a.correct ?? '–')}</td><td class="n">${esc(a.incorrect ?? '–')}</td><td class="n"><b>${a.group === 'NEUTRAL' ? 'up ' + pct(a.up_share_pct) : pct(a.accuracy_pct)}</b></td>
  <td class="n">${a.wilson95_pct ? esc(a.wilson95_pct.join('–')) + '%' : '–'}</td><td class="n">${pct(a.chance_same_mix_pct)}</td><td class="n">${pct(a.mean_directional_return_pct ?? a.mean_raw_return_pct)}</td><td class="n">${pct(a.median_directional_return_pct ?? a.median_raw_return_pct)}</td>
  <td class="n">${num(a.p_binom_gt50)}</td><td class="n">${num(a.p_bh)}</td><td class="n">${num(a.p_holm)}</td></tr>`).join('') + '</tbody>';
  document.querySelectorAll('#yt th').forEach(th => th.onclick = () => { sortDir = sortKey === th.dataset.k ? -sortDir : -1; sortKey = th.dataset.k; yogaTable(); }); }
$('#yf').onchange = yogaTable;
// ---------------- calendar
const Y0 = new Date(D.intervals[0][0]*1000), Y1 = new Date(D.intervals.at(-1)[1]*1000);
opts($('#cy'), Array.from({length: Y1.getUTCFullYear() - Y0.getUTCFullYear() + 1}, (_, i) => Y0.getUTCFullYear() + i));
opts($('#cm'), [...Array(12).keys()].map(m => m + 1), ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']);
$('#cy').value = 2026; $('#cm').value = 11; ['#cy','#cm','#cv'].forEach(s => $(s).onchange = calendar);
function nyDate(t){ const p = nyParts(t); return `${p.year}-${p.month}-${p.day}` }
let IVD = null;
function ivDates(){ if (!IVD) IVD = D.intervals.map(v => [nyDate(v[0]), nyDate(v[1])]); return IVD; }
function calendar(){ const y = +$('#cy').value, m = +$('#cm').value, view = $('#cv').value;
  if (view === 'year'){ let h = ''; for (let mm = 1; mm <= 12; mm++){ const first = new Date(Date.UTC(y, mm-1, 1)), n = new Date(Date.UTC(y, mm, 0)).getUTCDate(); let cells = '<span></span>'.repeat(first.getUTCDay());
      for (let d = 1; d <= n; d++){ const noon = Date.UTC(y, mm-1, d, 17)/1000, iv = D.intervals.find(v => v[0] <= noon && noon < v[1]); cells += `<span title="${y}-${mm}-${d} ${iv ? esc(D.yogas[iv[2]-1]) : ''}" style="background:var(--band-${iv ? (iv[3] === 'B' ? 'up' : iv[3] === 'R' ? 'dn' : 'nt') : 'nt'});${iv && iv[3] !== 'N' ? 'outline:1px solid var(--' + (iv[3] === 'B' ? 'up' : 'dn') + ')' : ''}"></span>`; }
      h += `<div><b>${['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][mm-1]}</b><div class="mini">${cells}</div></div>`; }
    $('#calv').innerHTML = `<p class="s">Each square: the yoga in force at 12:00 New York time; outlined squares are bullish (green) or bearish (red) yogas.</p><div class="year">${h}</div>`; return; }
  const first = new Date(Date.UTC(y, m-1, 1)), n = new Date(Date.UTC(y, m, 0)).getUTCDate();
  let h = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].map(d => `<div class="s"><b>${d}</b></div>`).join('') + '<div></div>'.repeat(first.getUTCDay());
  const lo = Date.UTC(y, m-1, 1)/1000 - 2*86400, hi = Date.UTC(y, m, 1)/1000 + 2*86400, dd = ivDates();
  const cand = D.intervals.map((v, i) => [v, i]).filter(([v]) => v[1] >= lo && v[0] <= hi);
  for (let d = 1; d <= n; d++){ const key = `${y}-${String(m).padStart(2,'0')}-${String(d).padStart(2,'0')}`;
    const its = cand.filter(([v, i]) => dd[i][0] === key || dd[i][1] === key || (dd[i][0] < key && dd[i][1] > key));
    h += `<div class="day"><div class="d">${d}</div>` + its.map(([v, i]) => { const p = nyParts(v[0]), e = nyParts(v[1]); return `<span class="yi ${v[3]}" style="background:var(--band-${v[3] === 'B' ? 'up' : v[3] === 'R' ? 'dn' : 'nt'})" data-i="${i}">${dd[i][0] === key ? p.hour + ':' + p.minute : '…'} ${esc(D.yogas[v[2]-1])}${dd[i][1] === key ? ' →' + e.hour + ':' + e.minute : ''}</span>` }).join('') + '</div>'; }
  $('#calv').innerHTML = `<p class="s">All times America/New_York (EST/EDT). Start → end within the day; “…” means the yoga began on an earlier day.</p><div class="cal">${h}</div>`;
  document.querySelectorAll('.yi').forEach(e => e.onclick = () => detail(+e.dataset.i)); }
function detail(i){ const v = D.intervals[i]; $('#detail').innerHTML = `<b>${esc(D.yogas[v[2]-1])}</b> (yoga ${v[2]}) · <span class="chip ${v[3]}">${v[3] === 'B' ? 'BULLISH' : v[3] === 'R' ? 'BEARISH' : 'NEUTRAL'}</span><br>
  Start ${esc(fmt(v[0]))} · end ${esc(fmt(v[1]))} · ${((v[1]-v[0])/3600).toFixed(2)} h<br>UTC ${new Date(v[0]*1000).toISOString()} → ${new Date(v[1]*1000).toISOString()}<br>
  Overlap with COMEX Globex hours ${v[4]} h · NYSE hours ${v[5]} h`; }
// ---------------- price chart
opts($('#res'), Object.keys(D.series), Object.keys(D.series).map(k => ({'1d':'Daily (settlement)','60m':'Hourly','15m':'15-minute','5m':'5-minute','1m':'1-minute'}[k] || k)));
opts($('#yogaF'), ['all8','bull','bear','all'].concat(D.yogas), ['All eight selected','Bullish only','Bearish only','All 27 (incl. neutral)'].concat(D.yogas));
['#res','#yogaF','#from','#to','#marks'].forEach(s => $(s).onchange = chart);
function chart(){ const S = D.series[$('#res').value]; if (!S) return; let a = Date.parse($('#from').value)/1000 || S.t[0], b = Date.parse($('#to').value)/1000 || S.t.at(-1);
  if (!$('#from').value){ a = Math.max(S.t[0], S.t.at(-1) - ({'1d': 365, '60m': 60, '15m': 14, '5m': 5}[S.interval] || 30) * 86400); }
  const idx = S.t.map((t, i) => i).filter(i => S.t[i] >= a && S.t[i] <= b); if (idx.length < 2){ $('#chart').innerHTML = '<p class="s">No prices in this range for this resolution.</p>'; return; }
  const W = 1200, H = 380, L = 56, T = 10, B = 26, xs = t => L + (t - a) / (b - a) * (W - L - 8), cs = idx.map(i => S.c[i]), lo = Math.min(...cs), hi = Math.max(...cs), ys = c => T + (hi - c) / (hi - lo || 1) * (H - T - B);
  const f = $('#yogaF').value, keep = v => f === 'all' ? true : f === 'all8' ? v[3] !== 'N' : f === 'bull' ? v[3] === 'B' : f === 'bear' ? v[3] === 'R' : D.yogas[v[2]-1] === f;
  let g = ''; for (const v of D.intervals){ if (v[1] < a || v[0] > b || !keep(v)) continue; const x0 = xs(Math.max(v[0], a)), x1 = xs(Math.min(v[1], b));
    g += `<rect x="${x0}" y="${T}" width="${Math.max(0.5, x1 - x0)}" height="${H - T - B}" fill="var(--band-${v[3] === 'B' ? 'up' : v[3] === 'R' ? 'dn' : 'nt'})"><title>${esc(D.yogas[v[2]-1])} ${esc(fmt(v[0]))} – ${esc(fmt(v[1]))}</title></rect>`;
    if (v[3] !== 'N') g += `<line x1="${x0}" x2="${x0}" y1="${T}" y2="${H-B}" stroke="var(--${v[3] === 'B' ? 'up' : 'dn'})" stroke-width=".6" opacity=".6"/>`; }
  const path = idx.map((i, k) => (k ? 'L' : 'M') + xs(S.t[i]).toFixed(1) + ',' + ys(S.c[i]).toFixed(1)).join('');
  let marks = ''; const mh = $('#marks').value; if (mh !== 'none'){ for (const o of R().observations){ if (o[1] !== mh || o[0] !== $('#sess').value.slice(0,4)) continue; const te = Date.parse(o[3])/1000, tx = Date.parse(o[5])/1000;
      if (te < a || tx > b) continue; const c = o[7] === 'correct' ? 'var(--up)' : o[7] === 'incorrect' ? 'var(--dn)' : 'var(--nt)';
      marks += `<line x1="${xs(te)}" y1="${ys(o[4])}" x2="${xs(tx)}" y2="${ys(o[6])}" stroke="${c}" stroke-width="1.6"/><circle cx="${xs(te)}" cy="${ys(o[4])}" r="2.6" fill="${c}"><title>entry ${esc(fmt(te))} ${o[4]}</title></circle><rect x="${xs(tx)-2}" y="${ys(o[6])-2}" width="4" height="4" fill="${c}"><title>exit ${esc(fmt(tx))} ${o[6]} (${esc(o[7])})</title></rect>`; } }
  let ax = ''; for (let k = 0; k <= 4; k++){ const c = lo + (hi - lo) * k / 4; ax += `<text x="4" y="${ys(c)+4}">${c.toFixed(0)}</text>`; }
  for (let k = 0; k <= 5; k++){ const t = a + (b - a) * k / 5; ax += `<text x="${xs(t) - 30}" y="${H - 8}">${esc(fmt(t).slice(0, 12))}</text>`; }
  $('#chart').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Gold price with yoga intervals">${g}<path d="${path}" fill="none" stroke="var(--fg)" stroke-width="1.2"/>${marks}${ax}</svg>
  <p class="s">${esc(S.dataset)} (${esc(S.basis)}), ${idx.length} points; bands: bullish green, bearish red, neutral grey. Entry/exit marks: run ${esc(R().run_id)}, ${esc($('#sess').value)}, horizon ${esc(mh)}; green correct, red incorrect. A historical illustration, not a recommendation.</p>`; }
// ---------------- statistics
function bars(items, opt={}){ if (!items.length) return '<p class="s">No data.</p>'; const W = 1200, rowH = 22, H = items.length * rowH + 30, L = 220, xs = v => L + v / 100 * (W - L - 60);
  let s = `<line x1="${xs(50)}" x2="${xs(50)}" y1="0" y2="${H-20}" stroke="var(--mut)" stroke-dasharray="4 3"/>`;
  items.forEach((it, k) => { const y = k * rowH + 4, c = it.cls === 'B' ? 'var(--up)' : it.cls === 'R' ? 'var(--dn)' : 'var(--acc)';
    s += `<text x="4" y="${y + 14}">${esc(it.label)}</text>`; if (it.v != null){ s += `<rect x="${xs(0)}" y="${y + 3}" width="${xs(it.v) - xs(0)}" height="14" fill="${c}" opacity=".75"><title>${esc(it.label)}: ${it.v}% (n ${it.n})</title></rect>`;
      if (it.ci) s += `<line x1="${xs(it.ci[0])}" x2="${xs(it.ci[1])}" y1="${y + 10}" y2="${y + 10}" stroke="var(--fg)"/>`; if (it.chance != null) s += `<line x1="${xs(it.chance)}" x2="${xs(it.chance)}" y1="${y+1}" y2="${y+19}" stroke="var(--fg)" stroke-width="2"/>`;
      s += `<text x="${xs(it.v) + 4}" y="${y + 14}">${it.v.toFixed(1)}% · n ${it.n}</text>`; } });
  return `<svg viewBox="0 0 ${W} ${H}">${s}<text x="${xs(50)-8}" y="${H-4}">50%</text></svg>`; }
function hist(h, mark, label){ if (!h || !h.counts) return ''; const W = 600, H = 160, mx = Math.max(...h.counts), n = h.counts.length, lo = h.edges[0], hi = h.edges[n], xs = v => 30 + (v - lo) / (hi - lo) * (W - 40);
  let s = h.counts.map((c, i) => `<rect x="${xs(h.edges[i])}" y="${H - 20 - c / mx * (H - 40)}" width="${Math.max(1, xs(h.edges[i+1]) - xs(h.edges[i]) - 1)}" height="${c / mx * (H - 40)}" fill="var(--acc)" opacity=".6"/>`).join('');
  if (mark != null && mark >= lo && mark <= hi) s += `<line x1="${xs(mark)}" x2="${xs(mark)}" y1="10" y2="${H-20}" stroke="var(--dn)" stroke-width="2"/>`;
  return `<div><svg viewBox="0 0 ${W} ${H}">${s}<text x="30" y="${H-4}">${(lo*100).toFixed(1)}%</text><text x="${W-60}" y="${H-4}">${(hi*100).toFixed(1)}%</text></svg><p class="s">${esc(label)}</p></div>`; }
function stats(){ const r = R(), q = sel();
  const yo = ['Priti','Saubhagya','Shiva','Atiganda','Dhriti','Vyaghata','Siddhi','Shukla','BULLISH','BEARISH','ALL8'];
  const by = rows().filter(a => yo.includes(a.group)).map(a => ({label: a.group, v: a.accuracy_pct, n: (a.correct||0) + (a.incorrect||0), ci: a.wilson95_pct, chance: a.chance_same_mix_pct, cls: ['Priti','Saubhagya','Shiva','BULLISH'].includes(a.group) ? 'B' : a.group === 'ALL8' ? '' : 'R'}));
  const yr = (r.dimensions.year || []).filter(d => d.session === q.s && d.horizon === q.h && d.group === 'ALL8').map(d => ({label: d.value, v: d.accuracy_pct, n: d.correct + d.incorrect, ci: d.wilson95_pct, chance: d.chance_same_mix_pct}));
  const hz = r.accuracy.filter(a => a.session === q.s && a.split === q.p && a.group === 'ALL8' && a.threshold_pct === q.t).map(a => ({label: a.horizon, v: a.accuracy_pct, n: (a.correct||0) + (a.incorrect||0), ci: a.wilson95_pct, chance: a.chance_same_mix_pct}));
  const bb = ['BULLISH','BEARISH'].map(g => rows(g)[0]).filter(Boolean).map(a => ({label: a.group, v: a.accuracy_pct, n: a.correct + a.incorrect, ci: a.wilson95_pct, chance: a.chance_same_mix_pct, cls: a.group === 'BULLISH' ? 'B' : 'R'}));
  const reg = []; for (const dim of ['regime_trend','regime_vol','regime_momentum']) for (const d of (r.dimensions[dim] || []).filter(d => d.session === q.s && d.horizon === q.h)) reg.push(d);
  const t = r.tests.find(x => x.split === q.p && x.session === q.s && x.horizon === q.h) || r.tests.find(x => x.split === 'all' && x.session === q.s && x.horizon === q.h);
  const dist = (r.distributions || []).find(d => d.session === q.s && d.horizon === q.h);
  const perf = r.performance.filter(x => x.session === q.s && x.horizon === q.h);
  const bm = r.benchmarks.find(x => x.split === q.p && x.session === q.s && x.horizon === q.h);
  const oos = r.accuracy.filter(a => a.split === 'test' && a.session === q.s && a.threshold_pct === q.t && ['ALL8','BULLISH','BEARISH'].includes(a.group));
  let h = `<h2>Accuracy by yoga</h2><p class="s">Bars: accuracy; thin line: Wilson 95% interval; thick tick: chance for the same mix; dashed: 50%.</p>${bars(by)}<h2>Bullish versus bearish</h2>${bars(bb)}<h2>Accuracy by year (all eight)</h2>${bars(yr)}<h2>Accuracy by holding period (all eight)</h2>${bars(hz)}`;
  if (dist){ const W = 600, H = 160, mx = Math.max(...dist.counts); h += `<h2>Return distribution (directional returns, all eight)</h2><svg viewBox="0 0 ${W} ${H}">` + dist.counts.map((c, i) => `<rect x="${30 + i * (W - 40) / dist.counts.length}" y="${H - 20 - c / mx * (H - 40)}" width="${(W - 40) / dist.counts.length - 1}" height="${c / mx * (H - 40)}" fill="${dist.edges[i] >= 0 ? 'var(--up)' : 'var(--dn)'}" opacity=".6"/>`).join('') + `<text x="30" y="${H-4}">${dist.edges[0].toFixed(2)}%</text><text x="${W-70}" y="${H-4}">${dist.edges.at(-1).toFixed(2)}%</text></svg><p class="s">n ${dist.n}; clipped at ±${dist.clipped_at_pct.toFixed(2)}% (99th percentile).</p>`; }
  if (t && t.bootstrap_day){ h += `<h2>Statistical tests (all eight, ${esc(t.split)})</h2><div class="wrap"><table><tbody>
    <tr><td>Binomial (H0 accuracy = 50%, H1 > 50%)</td><td class="n">n ${t.decided} · ${t.accuracy_pct}% · p ${num(t.p_binom_gt50)} · BH ${num(t.p_bh)} · Holm ${num(t.p_holm)}</td></tr>
    <tr><td>Cluster bootstrap by trading day (${t.bootstrap_day.reps} reps, seed ${t.bootstrap_day.seed})</td><td class="n">95% CI ${(t.bootstrap_day.ci95[0]*100).toFixed(1)}–${(t.bootstrap_day.ci95[1]*100).toFixed(1)}% · p ${num(t.bootstrap_day.p_one_sided_gt_50)}</td></tr>
    <tr><td>Cluster bootstrap by ISO week</td><td class="n">95% CI ${(t.bootstrap_week.ci95[0]*100).toFixed(1)}–${(t.bootstrap_week.ci95[1]*100).toFixed(1)}% · p ${num(t.bootstrap_week.p_one_sided_gt_50)}</td></tr>
    <tr><td>Permutation: ${esc(t.permutation_label_mapping.method)}</td><td class="n">p ${num(t.permutation_label_mapping.p_one_sided)} · null mean ${num(t.permutation_label_mapping.null_mean_pct, 2)}%</td></tr>
    <tr><td>Permutation: ${esc(t.permutation_circular_shift.method)}</td><td class="n">p ${num(t.permutation_circular_shift.p_one_sided)}</td></tr>
    <tr><td>Newey–West HAC t-test of mean directional return (lag ${t.hac_mean_directional_return.lag})</td><td class="n">mean ${num(t.hac_mean_directional_return.mean, 4)}% · t ${num(t.hac_mean_directional_return.t, 2)} · p ${num(t.hac_mean_directional_return.p_two_sided)}</td></tr>
    <tr><td>Autocorrelation of directional returns, lags 1–5</td><td class="n">${t.acf_directional_return.map(x => x.toFixed(3)).join(', ')}</td></tr>
    <tr><td>Non-overlapping subsample</td><td class="n">n ${t.non_overlapping.n} · ${t.non_overlapping.accuracy_pct}% · p ${num(t.non_overlapping.p_binom_gt50)}</td></tr></tbody></table></div>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px">${hist(t.bootstrap_day.histogram, null, 'Bootstrap distribution of accuracy (day clusters)')}${hist(t.permutation_label_mapping.histogram, t.accuracy_pct/100, 'Null distribution, random yoga lists; red: observed')}${hist(t.permutation_circular_shift.histogram, t.accuracy_pct/100, 'Null distribution, circular shifts; red: observed')}</div>`; }
  h += `<h2>Market regimes (at entry, from earlier prices only)</h2><div class="wrap"><table><thead><tr><th>Dimension</th><th>Regime</th><th>Group</th><th>n</th><th>Accuracy</th><th>Chance</th><th>Mean dir. ret.</th><th>p (>50%)</th></tr></thead><tbody>` +
    reg.map(d => `<tr><td>${esc(d.dimension.replace('regime_',''))}</td><td>${esc(d.value)}</td><td>${esc(d.group)}</td><td class="n">${d.correct + d.incorrect}</td><td class="n">${pct(d.accuracy_pct)}</td><td class="n">${pct(d.chance_same_mix_pct)}</td><td class="n">${pct(d.mean_directional_return_pct)}</td><td class="n">${num(d.p_binom_gt50)}</td></tr>`).join('') + '</tbody></table></div>';
  h += `<h2>Out-of-sample (final test period 2024-01-01 – 2026-11-28)</h2><div class="wrap"><table><thead><tr><th>Horizon</th><th>Group</th><th>n</th><th>Accuracy</th><th>Wilson 95%</th><th>Chance</th><th>p (>50%)</th><th>p vs chance</th></tr></thead><tbody>` +
    oos.map(a => `<tr><td>${esc(a.horizon)}</td><td>${esc(a.group)}</td><td class="n">${(a.correct||0) + (a.incorrect||0)}</td><td class="n">${pct(a.accuracy_pct)}</td><td class="n">${a.wilson95_pct ? a.wilson95_pct.join('–') + '%' : '–'}</td><td class="n">${pct(a.chance_same_mix_pct)}</td><td class="n">${num(a.p_binom_gt50)}</td><td class="n">${num(a.p_vs_chance_two_sided)}</td></tr>`).join('') + '</tbody></table></div>';
  if (bm) h += `<h2>Comparison models (same observations, ${esc(bm.split)})</h2><div class="wrap"><table><thead><tr><th>Model</th><th>n</th><th>Model accuracy</th><th>Yoga accuracy (same obs.)</th><th>Yoga − model</th><th>McNemar p</th></tr></thead><tbody>` +
    bm.models.map(m => `<tr><td>${esc(m.model)}</td><td class="n">${m.n}</td><td class="n">${pct(m.accuracy_pct)}</td><td class="n">${pct(m.yoga_accuracy_same_obs_pct)}</td><td class="n">${m.difference_pct == null ? '–' : m.difference_pct.toFixed(2)}</td><td class="n">${num(m.mcnemar_p)}</td></tr>`).join('') + `</tbody></table></div><p class="s">Yoga list: ${pct(bm.yoga_accuracy_pct)} on ${bm.yoga_n} calls.</p>`;
  h += `<h2>Simulated performance (separate from accuracy)</h2><p class="s">Non-overlapping trades, compounded; costs in USD/oz round trip are <b>assumptions</b>. Price basis ${esc((perf[0]||{}).price_basis)}: ${perf.length && perf[0].executable ? 'executable bid/ask' : 'not executable – illustrative only'}. Risk-free rate ${perf.length ? perf[0].risk_free_rate_annual : 0}.</p><div class="wrap"><table><thead><tr><th>Split</th><th>Costs</th><th>Trades</th><th>Win / loss</th><th>Gross</th><th>Net</th><th>Profit factor</th><th>Expectancy</th><th>Max DD</th><th>Sharpe</th><th>Sortino</th><th>Same trades, always long</th></tr></thead><tbody>` +
    perf.map(p => `<tr><td>${esc(p.split)}</td><td>${esc(p.cost_scenario)} (${p.cost_usd_round_trip})</td><td class="n">${p.trades}</td><td class="n">${p.winning} / ${p.losing}</td><td class="n">${pct(p.gross_return_pct)}</td><td class="n">${pct(p.net_return_pct)}</td><td class="n">${num(p.profit_factor, 2)}</td><td class="n">${pct(p.expectancy_pct)}</td><td class="n">${pct(p.max_drawdown_pct)}</td><td class="n">${num(p.sharpe, 2)}</td><td class="n">${num(p.sortino, 2)}</td><td class="n">${pct(p.same_trades_always_long_net_return_pct)}</td></tr>`).join('') + '</tbody></table></div>';
  const pe = perf.find(p => p.split === 'all' && p.cost_scenario === 'none'); if (pe && pe.equity_curve.length > 1){ const W = 1200, H = 200, e = pe.equity_curve, t0 = e[0][0], t1 = e.at(-1)[0], v0 = Math.min(...e.map(x => x[1]), 1), v1 = Math.max(...e.map(x => x[1]), 1);
    const xs = t => 50 + (t - t0) / (t1 - t0 || 1) * (W - 60), ys = v => 10 + (v1 - v) / (v1 - v0 || 1) * (H - 30);
    h += `<svg viewBox="0 0 ${W} ${H}"><line x1="50" x2="${W-10}" y1="${ys(1)}" y2="${ys(1)}" stroke="var(--mut)" stroke-dasharray="4 3"/><path d="${e.map((x, k) => (k ? 'L' : 'M') + xs(x[0]).toFixed(1) + ',' + ys(x[1]).toFixed(1)).join('')}" fill="none" stroke="var(--acc)" stroke-width="1.5"/><text x="4" y="${ys(v1)+4}">${v1.toFixed(2)}</text><text x="4" y="${ys(v0)}">${v0.toFixed(2)}</text></svg><p class="s">Equity curve, no costs, all periods (growth of 1).</p>`; }
  $('#st').innerHTML = h; }
function quality(){ const r = R(); let h = '';
  for (const [sess, rep] of Object.entries(r.quality)){ h += `<h2>${esc(r.provenance.data.dataset)} · ${esc(sess)} · ${esc(rep.status)}</h2><p class="s">${esc(rep.records)} records, ${esc(rep.first)} – ${esc(rep.last)}; bid/ask ${rep.bid_ask_available ? 'available' : 'not provided by the source'}; volume ${rep.volume_available ? 'source-reported (futures exchange volume, not spot)' : 'not provided'}.</p>
    <div class="wrap"><table><thead><tr><th>Check</th><th>Count</th><th>Detail</th><th>Examples (UTC)</th></tr></thead><tbody>` + Object.entries(rep.checks).map(([k, c]) => `<tr><td>${esc(k)}</td><td class="n">${c.count}</td><td class="s">${esc(c.detail)}</td><td class="s">${esc(c.examples.slice(0, 8).join(', '))}</td></tr>`).join('') + `</tbody></table></div>
    <p class="s">Coverage by year: ${Object.entries(rep.coverage_by_year).map(([y, n]) => esc(y) + ' ' + n).join(' · ')}</p>`; }
  const v = r.validation; h += `<h2>Astronomical calculation and transition validation: ${esc(v.status)}</h2><div class="wrap"><table><tbody>
    <tr><td>Structural</td><td>${esc(v.structural.transitions)} transitions (expected ${esc(v.structural.expected_transitions)}), ${esc(v.structural.intervals)} intervals, durations ${esc(v.structural.min_duration_h)}–${esc(v.structural.max_duration_h)} h, bisection bracket ≤ ${esc(v.structural.max_bisection_bracket_s)} s, failures ${v.structural.failures.length}</td></tr>
    <tr><td>Independent (${esc(v.independent.method || v.independent.reason)})</td><td>${esc(v.independent.verified)} of ${esc(v.independent.transitions_checked)} within ${esc(v.independent.tolerance_s)} s; max ${esc(v.independent.max_abs_time_diff_s)} s (99th pct ${esc(v.independent.p99_abs_time_diff_s)} s); Sun ≤ ${esc(v.independent.max_abs_sun_diff_arcsec)}″, Moon ≤ ${esc(v.independent.max_abs_moon_diff_arcsec)}″, ayanamsa ${esc(v.independent.mean_ayanamsa_diff_arcsec)}″</td></tr>
    <tr><td>Published (${esc(v.published.source || v.published.reason)})</td><td>${esc(v.published.verified)} of ${esc(v.published.compared)} within ${esc(v.published.tolerance_s)} s; max ${esc(v.published.max_abs_time_diff_s)} s</td></tr></tbody></table></div>
    <button id="dl">Export quality records (CSV)</button>`;
  $('#dq').innerHTML = h; $('#dl').onclick = () => { const lines = [['session','check','count','detail','examples']]; for (const [s, rep] of Object.entries(r.quality)) for (const [k, c] of Object.entries(rep.checks)) lines.push([s, k, c.count, c.detail, c.examples.join('; ')]);
    const safe = x => { x = String(x); if (/^[=+\-@\t\r]/.test(x)) x = "'" + x; return '"' + x.replace(/"/g, '""') + '"' };
    const blob = new Blob([`# run ${r.run_id}\n` + lines.map(l => l.map(safe).join(',')).join('\n')], {type:'text/csv'}); const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `nitya_yoga_quality_${r.run_id}.csv`; a.click(); }; }
function config(){ const r = R(); $('#cf').innerHTML = `<h2>Research configuration ${esc(r.provenance.config_version)}</h2><p class="s">Configurations are versioned files (nitya_yoga/configs). This page is read-only: a change is made by creating a new version (<code>service.create_configuration</code> or a new file), which is recorded in the audit log and never overwrites a completed run.</p><pre style="white-space:pre-wrap;background:var(--card);padding:10px;border-radius:8px;font-size:12px">${esc(JSON.stringify(r.config, null, 1))}</pre>`; }
fill(); calendar(); detail(D.intervals.findIndex(v => v[3] === 'B'));
const h0 = location.hash.slice(1); show(['ov','yp','cal','px','stp','dqp','cfg'].includes(h0) ? h0 : 'ov');
}
"""


def write(run_ids: list[str], out: str | None = None, db_path=None, runs_dir=None) -> pathlib.Path:
    data = _round(collect(run_ids, db_path, runs_dir))
    payload = json.dumps(data, separators=(",", ":"), default=str).replace("</", "<\\/")
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nitya Yoga Research</title><style>{CSS}</style></head><body>
<header><b>Nitya Yoga Research Engine</b><nav>
<button data-p="ov">Overview</button><button data-p="yp">Yoga performance</button><button data-p="cal">Yoga calendar</button><button data-p="px">Price overlay</button>
<button data-p="stp">Statistics</button><button data-p="dqp">Data quality</button><button data-p="cfg">Configuration</button></nav>
<span style="flex:1"></span><button id="theme" class="ctl">Light / dark</button></header><main>
<div class="ctl"><label>Run <select id="run" aria-label="Research run"></select></label><label>Session <select id="sess" aria-label="Session"></select></label>
<label>Horizon <select id="hz" aria-label="Horizon"></select></label><label>Period <select id="split" aria-label="Period"></select></label><label>Threshold % <select id="th" aria-label="Threshold"></select></label></div>
<section id="ov"><div id="ovc"></div></section>
<section id="yp"><h2>Yoga performance</h2><div class="ctl"><label>Filter <select id="yf" aria-label="Filter"><option value="">All</option><option value="B">Bullish</option><option value="R">Bearish</option></select></label><span class="s">Click a column to sort.</span></div><div class="wrap"><table id="yt"></table></div></section>
<section id="cal"><h2>Historical Yoga calendar</h2><div class="ctl"><select id="cv" aria-label="View"><option value="month">Month</option><option value="year">Year</option></select><select id="cy" aria-label="Year"></select><select id="cm" aria-label="Month"></select></div><div id="calv"></div><div id="detail"></div></section>
<section id="px"><h2>Gold price and Yoga overlay</h2><div class="ctl"><label>Resolution <select id="res" aria-label="Resolution"></select></label><label>Yogas <select id="yogaF" aria-label="Yogas"></select></label>
<label>From <input id="from" type="date" aria-label="From"></label><label>To <input id="to" type="date" aria-label="To"></label><label>Entry/exit <select id="marks" aria-label="Entry and exit marks"><option value="none">none</option><option>H1</option><option>H24</option><option>NEXT</option><option>FULL</option></select></label></div>
<p class="s">1-minute XAUUSD was not available to this run; the resolutions listed are the ones imported.</p><div id="chart"></div></section>
<section id="stp"><div id="st"></div></section><section id="dqp"><div id="dq"></div></section><section id="cfg"><div id="cf"></div></section>
</main><script type="application/json" id="data">{payload}</script><script>{JS}</script></body></html>"""
    p = pathlib.Path(out) if out else DEFAULT_OUT
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(page, encoding="utf-8")
    return p
