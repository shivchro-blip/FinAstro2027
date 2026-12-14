"""Compare a regenerated build with an untouched Phase 2B checkout.

python tools/verify_phase2c.py /path/to/regenerated/repo /path/to/output
Run from the branch with the original build/ files still in place.
"""
import csv
import datetime as dt
import gzip
import json
from pathlib import Path
import sys

import backtest_market as bm
import combined_probability as cp
from forward_daybyday import CLOSED
from model_check_60d import table_rows


def read(path):
    with (gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()) as f:
        return json.load(f)


def write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def compare(build, dest):
    dest.mkdir(parents=True, exist_ok=True)
    old = bm.OUT
    new = build / 'build/pdfref'
    cache = new / 'backtest'
    index = 'market_backtest_2000-2026_ET.json'
    rows = []
    for stem, keys in [(index, ('spx','sensex')), ('calendar_rules_backtest_2000-2026_ET.json', ('spx','sensex','gold','silver'))]:
        for mk in keys:
            for version, folder in [('archive',old), ('replay',new)]:
                js = read(folder / stem)
                data = js['markets'][mk]
                for section in ['pooled','walk_forward']:
                    if section in data:
                        r = data[section]
                        rows.append(dict(source=stem.split('_')[0], market=mk, series=section, version=version,
                                         wins=r['worked'], decided=r['decided'], hit=r['hit'], base=r['base']))
    events = read(cache / 'market_events_2000-2026.json.gz')
    print(len(events), 'events')
    for key in ('spx','sensex'):
        mk = bm.Market(key)
        pairs = [(e,s) for e in events if e['day'] and e['tone'] in ('Bullish','Bearish') and (s:=mk.score(e))]
        for basis in ('prior_close','open'):
            group = []
            for e,s in pairs:
                i = mk.D.index(s['entry']) - 1
                group.append((e, mk.result(i,i+s['n'],s['year'],basis=='open')))
            r = bm.aggregate(group,mk)
            n = r['worked']+r['failed']
            rows.append(dict(source='market',market=key,series='day_only',version=basis,wins=r['worked'],
                             decided=n,hit=round(100*r['worked']/n,3),base=round(100*r['exp']/n,3)))
    write(dest/'phase2c_indices.csv',rows)
    model = read(new/'combined_probability_60d_ET.json')
    rows = []
    with (old.parents[1]/'docs/phase2_model.csv').open() as f:
        for x in csv.DictReader(f):
            m,p,t = x['market'],x['period'],x['target']
            r = model['markets'][m][p][t]['all']
            rows.append(dict(market=m,period=p,target=t,before_n=x['new_n'],before_skill=x['new_skill_pct'],
                             after_n=r['n'],after_skill=r['skill'],brier=r['brier'],base_brier=r['brier_base']))
    write(dest/'phase2c_model.csv',rows)
    for m in ('gold','silver'):
        end = dt.date(2027,12,31)
        frozen = cp.frozen_labels(read(cache/f'{m}_label_history.json.gz'),end)
        pub = table_rows(old/f'{m}_signals_2026-11-22_to_2027-12-31_ET.json')
        dates = [end-dt.timedelta(days=i) for i in range((end-dt.date(2026,11,23)).days+1)]
        sessions = [d for d in dates if d.weekday()<5 and d not in CLOSED[m]]
        print(m, sum(cp.tbl_state(pub.get(d))!=cp.tbl_state(frozen.get(d)) for d in sessions), 'different of',len(sessions))
        seen = set()
        for f in sorted(cache.glob('days_2027-*.json.gz')):
            for x in read(f)['days']:
                d = dt.date.fromisoformat(x['date'])
                if m in x['prob']:
                    assert x['prob'][m]['st']['table']==cp.tbl_state(frozen.get(d)), (m,d)
                    seen.add(d)
        if seen:
            assert seen == {d for d in sessions if d.year==2027}
        print(m,len(seen),'calendar sessions checked')


if __name__ == '__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]))
