#!/usr/bin/env python3
"""Fetch ESPN's public rostered percentages (share of ESPN leagues that roster each player) and save own.json:
{at, src, season, rows: {"<normalized name>|<POS>": percent}}. Runs in GitHub Actions (see .github/workflows/fantasycalc.yml)."""
import json, re, time, unicodedata, urllib.request, datetime
POS = {1: 'QB', 2: 'RB', 3: 'WR', 4: 'TE'}
def norm(n):
    n = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode().lower()
    n = re.sub(r'\b(jr|sr|ii|iii|iv|v)\b\.?', '', n)
    return re.sub(r'[^a-z]', '', n)
now = datetime.datetime.utcnow(); season = now.year if now.month >= 3 else now.year - 1
flt = {"players": {"filterSlotIds": {"value": [0, 2, 4, 6]}, "limit": 2000, "sortPercOwned": {"sortPriority": 1, "sortAsc": False}}}
url = f'https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{season}/segments/0/leaguedefaults/3?view=kona_player_info'
data = None
for attempt in range(3):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'dynasty-value-board', 'X-Fantasy-Filter': json.dumps(flt), 'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=40) as r: data = json.load(r); break
    except Exception as e:
        print('retry', e); time.sleep(5)
if not data: raise SystemExit('no data from ESPN')
rows = {}
for x in data.get('players', []):
    p = x.get('player') or {}; pos = POS.get(p.get('defaultPositionId'))
    pct = ((p.get('ownership') or {}).get('percentOwned'))
    if pos and p.get('fullName') and pct is not None: rows[norm(p['fullName']) + '|' + pos] = round(float(pct), 1)
print('players:', len(rows), 'sample:', list(rows.items())[:5])
if len(rows) < 200: raise SystemExit('too few players')
json.dump({'at': int(time.time() * 1000), 'src': "ESPN public rostered % (share of ESPN leagues rostering the player)", 'season': season, 'rows': rows}, open('own.json', 'w'), separators=(',', ':'))
