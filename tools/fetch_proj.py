#!/usr/bin/env python3
"""Weekly fantasy projections from two public sources, for comparing with the board's own (This week page):
  Sleeper  https://api.sleeper.app/projections/nfl/<season>/<week>   (PPR / half / standard points + stat line)
  ESPN     fantasy.espn.com kona_player_info, projected stats (statSourceId 1) per week, PPR points
Saves proj.json: {at, season, week, sleeper: {week: {sleeper_id: [ppr, half, std]}}, espn: {week: {"normname|POS": ppr}}}
for every regular-season week so far plus the next one, so past weeks can be scored against what happened."""
import json, re, time, unicodedata, urllib.request, datetime, os
UA = {'User-Agent': 'dynasty-value-board', 'Accept': 'application/json'}
def get(url, headers=None, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=60) as r: return json.load(r)
        except Exception as e: print('retry', url[:90], e); time.sleep(4)
    return None
def norm(n):
    n = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode().lower()
    n = re.sub(r'\b(jr|sr|ii|iii|iv|v)\b\.?', '', n); return re.sub(r'[^a-z]', '', n)
state = get('https://api.sleeper.app/v1/state/nfl') or {}
season = int(state.get('season') or datetime.datetime.utcnow().year); week = int(state.get('week') or 1)
if state.get('season_type') != 'regular': print('not regular season:', state.get('season_type'))
old = json.load(open('proj.json')) if os.path.exists('proj.json') else {}
out = {'at': int(time.time()*1000), 'season': season, 'week': week, 'sleeper': old.get('sleeper', {}) if old.get('season') == season else {}, 'espn': {}}
# Sleeper: refetch the current and next week every run; earlier weeks only if missing (they don't change after kickoff)
for w in range(1, min(week + 1, 18) + 1):
    if str(w) in out['sleeper'] and w < week: continue
    q = '&'.join('position[]=' + p for p in ['QB', 'RB', 'WR', 'TE'])
    a = get(f'https://api.sleeper.app/projections/nfl/{season}/{w}?season_type=regular&{q}')
    if not a: continue
    m = {}
    for x in a:
        st = x.get('stats') or {}
        if st.get('pts_ppr') is None: continue
        m[str(x['player_id'])] = [round(st.get('pts_ppr', 0), 2), round(st.get('pts_half_ppr', 0), 2), round(st.get('pts_std', 0), 2)]
    out['sleeper'][str(w)] = m; print('sleeper week', w, len(m))
# ESPN: one call returns every week's projection for each player
wks = list(range(1, min(week + 1, 18) + 1))   # ESPN stat ids: "11<season><week>" = projected, single week
flt = {"players": {"filterSlotIds": {"value": [0, 2, 4, 6]}, "limit": 1200, "sortPercOwned": {"sortPriority": 1, "sortAsc": False},
                   "filterStatsForTopScoringPeriodIds": {"value": len(wks), "additionalValue": [f"11{season}{w}" for w in wks]}}}
d = get(f'https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{season}/segments/0/leaguedefaults/3?view=kona_player_info', {'X-Fantasy-Filter': json.dumps(flt)})
POS = {1: 'QB', 2: 'RB', 3: 'WR', 4: 'TE'}
for x in (d or {}).get('players', []):
    p = x.get('player') or {}; pos = POS.get(p.get('defaultPositionId')); 
    if not pos or not p.get('fullName'): continue
    key = norm(p['fullName']) + '|' + pos
    for s in p.get('stats') or []:
        if s.get('statSourceId') == 1 and s.get('statSplitTypeId') == 1 and s.get('seasonId') == season and s.get('appliedTotal') is not None:
            out['espn'].setdefault(str(s['scoringPeriodId']), {})[key] = round(s['appliedTotal'], 2)
if d and d.get('players'): print('espn sample stats', json.dumps((d['players'][0].get('player') or {}).get('stats', [])[:2])[:400])
print('espn weeks', sorted(out['espn'], key=int), 'players in latest', len(out['espn'].get(str(week), {})))
if not out['sleeper'] and not out['espn']: raise SystemExit('no projections')
json.dump(out, open('proj.json', 'w'), separators=(',', ':'))
# the board only needs this week and next: a small copy for the artifact's database
ws = [str(w) for w in (week, week + 1)]
json.dump({'at': out['at'], 'season': season, 'week': week, 'sleeper': {w: out['sleeper'][w] for w in ws if w in out['sleeper']}, 'espn': {w: out['espn'][w] for w in ws if w in out['espn']}},
          open('proj_week.json', 'w'), separators=(',', ':'))
