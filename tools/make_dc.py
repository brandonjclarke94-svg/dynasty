#!/usr/bin/env python3
"""NFL depth charts (nflverse, from ESPN, refreshed daily): each RB/WR/TE's place on his team's latest depth chart, for the
board's rookie rankings. Usage: python3 tools/make_dc.py dc.json [season]
Tier: RB and TE = place at the position (1 = starter, 2 = next up...); WR = 1 for the top three, 2 for the next three, and so on."""
import sys, json, re, time, datetime, math, urllib.request, io
import pandas as pd
out = sys.argv[1]; now = datetime.datetime.utcnow()
season = int(sys.argv[2]) if len(sys.argv) > 2 else (now.year if now.month >= 3 else now.year - 1)
url = f'https://github.com/nflverse/nflverse-data/releases/download/depth_charts/depth_charts_{season}.parquet'
d = pd.read_parquet(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'dynasty-value-board'}), timeout=120).read()))
d['t'] = pd.to_datetime(d.dt); d = d[d.t == d.team.map(d.groupby('team').t.max())]      # each team's newest chart
nm = lambda s: re.sub(r'[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', str(s).lower().replace('.', '').replace("'", '').replace('’', '')))
rows = {}
for pos in ('RB', 'WR', 'TE'):
    x = d[d.pos_abb == pos].groupby(['gsis_id', 'player_name', 'team']).pos_rank.min().reset_index()
    for r in x.itertuples():
        tier = int(math.ceil(r.pos_rank / 3)) if pos == 'WR' else int(r.pos_rank)
        k = nm(r.player_name)
        if k not in rows or tier < rows[k][2]: rows[k] = [r.team, pos, tier]
if len(rows) < 200: raise SystemExit('too few depth chart rows: %d' % len(rows))
json.dump({'at': int(time.time() * 1000), 'season': season, 'asof': str(d.t.max())[:10], 'src': 'nflverse depth charts (ESPN)', 'rows': rows}, open(out, 'w'), separators=(',', ':'))
print('depth chart rows:', len(rows), 'as of', str(d.t.max())[:10])
