#!/usr/bin/env python3
"""Sleeper's most-added and most-dropped players (all Sleeper leagues, last 24 hours), saved as trend.json, and a daily
archive in trend_hist.json so past weeks' top pickups can be looked back on. Runs in the repo's daily GitHub job."""
import json, time, urllib.request, datetime, os
def get(u):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'dynasty-value-board'}), timeout=30) as r: return json.load(r)
        except Exception as e: print('retry', e); time.sleep(4)
    raise SystemExit('no data from Sleeper')
B = 'https://api.sleeper.app/v1/players/nfl/trending/'
add = get(B + 'add?lookback_hours=24&limit=100'); drop = get(B + 'drop?lookback_hours=24&limit=50')
if len(add) < 10: raise SystemExit('too few')
now = int(time.time() * 1000); day = datetime.datetime.utcnow().strftime('%Y-%m-%d')
json.dump({'at': now, 'src': 'Sleeper trending: adds and drops across all Sleeper leagues, last 24 hours', 'add': [[x['player_id'], x['count']] for x in add], 'drop': [[x['player_id'], x['count']] for x in drop]}, open('trend.json', 'w'), separators=(',', ':'))
H = json.load(open('trend_hist.json')) if os.path.exists('trend_hist.json') else {'days': {}}
H['days'][day] = [[x['player_id'], x['count']] for x in add[:40]]
for d in sorted(H['days'])[:-400]: del H['days'][d]
H['at'] = now; json.dump(H, open('trend_hist.json', 'w'), separators=(',', ':'))
print('trending adds:', len(add), 'top:', add[0], '| history days:', len(H['days']))
