#!/usr/bin/env python3
"""FantasyPros dynasty POSITION lists (RB page, WR page, ...), latest scrape, from DynastyProcess's copy.
The board's expert blend works within each position. It used to take the order inside a position from FantasyPros'
overall list; the position pages are FantasyPros' own order at that position (e.g. Dec 25 2026: overall had Bijan 3.83 vs
Gibbs 4.17, the RB page had them tied at 1.6 with Gibbs listed first). Backtest 2020-24: RB and WR order from the position
pages scored a little better (RB 0.593->0.597 superflex, 0.604->0.609 1QB; WR equal or +0.001), QB and TE a little worse,
so the page uses it for RB and WR only.
Usage: python3 tools/make_ecrpos.py <db_fpecr.parquet or db_fpecr_latest.csv> <out ecrpos.json>"""
import json, sys
import pandas as pd
cols = ['page_type', 'scrape_date', 'player', 'pos', 'ecr']
d = pd.read_csv(sys.argv[1], usecols=cols) if sys.argv[1].endswith('.csv') else pd.read_parquet(sys.argv[1], columns=cols)
out = {'pos': {}}
for q in ['QB', 'RB', 'WR', 'TE']:
    r = d[(d.page_type == 'dynasty-' + q.lower()) & (d.pos == q)]
    if r.empty: continue
    sd = r.scrape_date.max(); g = r[r.scrape_date == sd].sort_values('ecr', kind='stable')
    out['pos'][q] = [[x.player, round(float(x.ecr), 2)] for x in g.itertuples()]
    out['date'] = max(out.get('date', ''), str(sd))
if not out['pos']: raise SystemExit('no position lists')
json.dump(out, open(sys.argv[2], 'w'), separators=(',', ':'))
print('position lists', out['date'], {q: len(v) for q, v in out['pos'].items()}, 'RB top:', ', '.join(p for p, _ in out['pos'].get('RB', [])[:4]))
