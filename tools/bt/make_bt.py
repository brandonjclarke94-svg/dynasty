#!/usr/bin/env python3
"""Backtest data for the Dynasty Value Board: every player's season and weekly stat lines since 2004, draft info, and
FantasyPros dynasty expert ranks over time (from DynastyProcess). Rebuilt each offseason so the backtest gains a season.
Usage: python3 tools/bt/make_bt.py <out bt.json> [work dir]      (needs: pip install pandas pyarrow)
Covers 2004 through the latest season whose regular-season file is out and finished (it stops at the first missing year)."""
import csv, io, json, os, sys, time, urllib.request
import pandas as pd

OUT = sys.argv[1] if len(sys.argv) > 1 else 'bt.json'
WD = sys.argv[2] if len(sys.argv) > 2 else 'bt_raw'
os.makedirs(WD, exist_ok=True)
BASE = 'https://github.com/nflverse/nflverse-data/releases/download/'
POS = ('QB', 'RB', 'WR', 'TE')

def fetch(url, fn):
    p = os.path.join(WD, fn)
    if os.path.exists(p) and os.path.getsize(p) > 0: return p
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=180) as r: data = r.read()
            open(p, 'wb').write(data); return p
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3)
        except Exception: time.sleep(3)
    raise SystemExit('download failed: ' + url)

def num(x):
    try: return float(x) if x not in ('', 'NA', None) else 0.0
    except ValueError: return 0.0
def line(r):
    fl = num(r['rushing_fumbles_lost']) + num(r['receiving_fumbles_lost']) + num(r['sack_fumbles_lost'])
    return [int(num(r.get('games', 1))), int(num(r['attempts'])), int(num(r['passing_yards'])), int(num(r['passing_tds'])), int(num(r['passing_interceptions'])),
            int(num(r['carries'])), int(num(r['rushing_yards'])), int(num(r['rushing_tds'])), int(num(r['targets'])), int(num(r['receptions'])),
            int(num(r['receiving_yards'])), int(num(r['receiving_tds'])), int(fl), int(num(r['passing_first_downs'])),
            int(num(r['receiving_first_downs'])), int(num(r['rushing_first_downs']))]

bio = {r['gsis_id']: r for r in csv.DictReader(open(fetch(BASE + 'players/players.csv', 'players.csv'), encoding='utf-8'))}
# seasons: stop at the first year without a finished regular season (its schedule still has unplayed regular-season games)
games = list(csv.DictReader(open(fetch(BASE + 'schedules/games.csv', 'games.csv'), encoding='utf-8')))
def finished(y):
    g = [x for x in games if x['season'] == str(y) and x['game_type'] == 'REG']
    return bool(g) and all(x['home_score'] not in ('', 'NA') for x in g)
years = []
for y in range(2004, 2100):
    if not finished(y): break
    years.append(y)
P, S, W = {}, {}, {}
for y in years:
    f = fetch(f'{BASE}stats_player/stats_player_reg_{y}.csv', f'reg_{y}.csv')
    if not f: years = [x for x in years if x < y]; break
    for r in csv.DictReader(open(f, encoding='utf-8')):
        pid = r['player_id']; b = bio.get(pid, {})
        pos = b.get('position') if b.get('position') in POS else r['position']
        if pos not in POS: continue
        S.setdefault(pid, {})[str(y)] = line(r)
        if pid not in P:
            P[pid] = {'n': r['player_display_name'], 'pos': pos, 'bd': b.get('birth_date') or None, 'dp': int(num(b.get('draft_pick'))) or None, 'dy': int(num(b.get('draft_year'))) or None}
for y in [x for x in years if x >= 2010]:   # weekly lines, for the mid-season checkpoints
    f = fetch(f'{BASE}stats_player/stats_player_week_{y}.csv', f'week_{y}.csv')
    if not f: continue
    for r in csv.DictReader(open(f, encoding='utf-8')):
        if r.get('season_type', 'REG') != 'REG' or r['player_id'] not in P: continue
        r2 = dict(r); r2['games'] = '1'
        W.setdefault(str(y), {}).setdefault(r['player_id'], {})[r['week']] = line(r2)
last = years[-1]
for pid, b in bio.items():   # drafted players who never played still count (bust risk)
    if pid in P or b.get('position') not in POS: continue
    dy = int(num(b.get('draft_year'))); dp = int(num(b.get('draft_pick')))
    if 2004 <= dy <= last and dp: P[pid] = {'n': b['display_name'], 'pos': b['position'], 'bd': b.get('birth_date') or None, 'dp': dp, 'dy': dy}
# expert consensus history (dynasty superflex and 1QB), mapped to gsis ids
ids = pd.read_csv(fetch('https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv', 'db_playerids.csv'), dtype=str)
fp2g = dict(zip(ids.fantasypros_id, ids.gsis_id))
d = pd.read_parquet(fetch('https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_fpecr.parquet', 'db_fpecr.parquet'), columns=['page_type', 'scrape_date', 'id', 'pos', 'ecr', 'player'])
d = d[d.page_type.isin(['dynasty-op', 'dynasty-overall']) & d.pos.isin(POS)]
d['g'] = d['id'].map(fp2g)
E = {}
for page, grp in d.groupby('page_type'):
    for sd, g2 in grp.groupby('scrape_date'):
        g2 = g2.dropna(subset=['g']).sort_values('ecr')
        E.setdefault(page, {})[str(sd)] = g2.g.tolist()
json.dump({'P': P, 'S': S, 'W': W, 'E': E}, open(OUT, 'w'))
print(f'backtest data: seasons {years[0]}-{last}, {len(P)} players, expert dates', {k: (min(v), max(v), len(v)) for k, v in E.items()}, 'unmapped share', round(float(d.g.isna().mean()), 3))
