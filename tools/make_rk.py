#!/usr/bin/env python3
"""Latest FantasyPros dynasty rookie consensus (DynastyProcess's copy), for the board's prospect rankings.
Usage: python3 tools/make_rk.py <db_fpecr.parquet> <out rk.json>
The page only uses it once it covers the coming class (FantasyPros switches classes around January)."""
import json, sys
import pandas as pd
d = pd.read_parquet(sys.argv[1], columns=['page_type', 'scrape_date', 'player', 'pos', 'ecr'])
r = d[(d.page_type == 'dynasty-rk') & d.pos.isin(['QB', 'RB', 'WR', 'TE'])]
if r.empty: raise SystemExit('no rookie rankings')
sd = r.scrape_date.max(); g = r[r.scrape_date == sd].sort_values('ecr')
json.dump({'date': str(sd), 'rows': [[x.player, x.pos, round(float(x.ecr), 2)] for x in g.itertuples()]}, open(sys.argv[2], 'w'), separators=(',', ':'))
print('rookie consensus', sd, len(g), 'players; top:', ', '.join(g.player.head(5)))
