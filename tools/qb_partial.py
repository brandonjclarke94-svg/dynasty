#!/usr/bin/env python3
"""QB partial games, run by the daily refresh right after build_board.py: python3 qb_partial.py out

Only one QB plays, so a game where he came in for under half the snaps (a backup's cameo, a mop-up drive, a trick play)
counts as the share he played, not a full game. Mason Rudolph's 2026: three cameos at 3-18% of snaps plus two starts
= 2.3 games, not 5, so his points per game read 10.7 instead of 4.9. Only games with a stat line count.
Backtested on 2020-23 boards (Dec 7 2026): overall accuracy unchanged (superflex 0.618 -> 0.620, 1QB 0.608 -> 0.607),
so this is about showing the right per-game numbers, not a model change.

Dec 12 2026: only for a QB who STARTED that game (his team's top-snap QB in its previous game, or the top-snap QB in this
one). A backup's relief appearance counts as a full game again: DJ Uiagalelei's 7-pass cameo with a touchdown, counted as 21%
of a game, read as a 20+ point per-game pace and lifted a backup to 10.5 a game and value 55 (45 as a full game).
Partial entries this script added earlier that fail the rule are removed (entries of 3 items; the builder's own
left-early entries have 2 and are never touched).

It adds entries to each QB's "px" (partial games) as [share, 1.0, 1] and recomputes field 17 ("gx": hundredths of a game
taken off) of his season lines, this season's weekly lines and s30 from all of his px entries, using the builder's own
formula. Safe to run twice."""
import csv, io, json, re, sys, time, urllib.request, datetime

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
BASE = 'https://github.com/nflverse/nflverse-data/releases/download/'

def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120) as r: return r.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3)
        except Exception: time.sleep(3)
    return None

def norm(s):
    s = s.lower(); s = re.sub(r"[.'’]", '', s); s = re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', s)
    return re.sub(r'[^a-z0-9]', '', s)

def num(x):
    try: return float(x) if x not in ('', 'NA', None) else 0.0
    except ValueError: return 0.0

QB = json.load(open(f'{OUT}/QB.json')); rows = QB['rows']
meta = json.load(open(f'{OUT}/meta.json')); S = int(meta['season']); w30 = meta.get('w30')
seasons = (S, S - 1, S - 2)

# gsis id for each QB row: the key is the builder's norm(name), plus the id's last 4 characters on a name clash
bio = list(csv.DictReader(io.StringIO(get(BASE + 'players/players.csv') or '')))
pfr2g = {b['pfr_id']: b['gsis_id'] for b in bio if b.get('pfr_id')}
SW, ids = {}, {}
for y in seasons:
    for r in csv.DictReader(io.StringIO(get(f'{BASE}stats_player/stats_player_week_{y}.csv') or '')):
        if r.get('season_type', 'REG') != 'REG': continue
        SW.setdefault((r['player_id'], y), set()).add(int(r['week']))
        if r.get('position') == 'QB' or num(r.get('attempts')) > 0:
            k = norm(r['player_display_name'])
            for kk in (k, k + r['player_id'][-4:]):
                if kk in rows: ids.setdefault(kk, set()).add(r['player_id'])
g2k = {next(iter(v)): k for k, v in ids.items() if len(v) == 1}

added = removed = 0
for y in seasons:
    t = get(f'{BASE}snap_counts/snap_counts_{y}.csv')
    R = [r for r in csv.DictReader(io.StringIO(t or '')) if r.get('game_type', 'REG') == 'REG' and r.get('position') == 'QB']
    # each team's top-snap QB in each game it played
    top = {}
    for r in R:
        tw = (r['team'], int(r['week'])); sn = num(r.get('offense_snaps'))
        if tw not in top or sn > top[tw][1]: top[tw] = (r['pfr_player_id'], sn)
    def started(pid, team, w):
        if top.get((team, w), (None,))[0] == pid: return True
        prev = [ww for (tt, ww) in top if tt == team and ww < w]
        return bool(prev) and top[(team, max(prev))][0] == pid
    for r in R:
        gid = pfr2g.get(r['pfr_player_id']); k = g2k.get(gid)
        if not k: continue
        p, w = num(r['offense_pct']), int(r['week'])
        if not (0 < p < 0.5) or w not in SW.get((gid, y), ()): continue
        e = rows[k]; px = e.setdefault('px', {}).setdefault(str(y), {}); old = px.get(str(w))
        if old is not None and len(old) != 3: continue   # already a partial game (left early): the builder's entry stands
        if not started(r['pfr_player_id'], r['team'], w):
            if old is not None: del px[str(w)]; removed += 1   # a backup's cameo: a full game
            continue
        if old is None: px[str(w)] = [round(p, 2), 1.0, 1]; added += 1

cutof = lambda v: 1 - max(0.05, v[0] / v[1])
for e in rows.values():
    # cameo entries just removed: this season's weekly lines go back to full games
    for w, l in (e.get('wk') or {}).items():
        if isinstance(l, list) and len(l) > 17 and l[17] and str(w) not in ((e.get('px') or {}).get(str(S)) or {}): l[17] = 0
    for y, ws in (e.get('px') or {}).items():
        a = e['s'].get(y)
        if not isinstance(a, list) or not a[0]: continue
        if not ws:
            if len(a) > 17: a[17] = 0
            if int(y) == S and isinstance(e.get('s30'), list) and len(e['s30']) > 17: e['s30'][17] = 0
            continue
        while len(a) < 18: a.append(0)
        a[17] = int(round(100 * min(sum(cutof(v) for v in ws.values()), a[0] - 0.05)))
        if int(y) == S:
            for w, v in ws.items():
                l = (e.get('wk') or {}).get(str(w))
                if isinstance(l, list):
                    while len(l) < 18: l.append(0)
                    l[17] = int(round(100 * cutof(v)))
            if w30 and isinstance(e.get('s30'), list):
                c30 = sum(cutof(v) for w, v in ws.items() if int(w) <= w30)
                if c30:
                    while len(e['s30']) < 18: e['s30'].append(0)
                    e['s30'][17] = int(round(100 * min(c30, e['s30'][0] - 0.05)))
                elif len(e['s30']) > 17: e['s30'][17] = 0
json.dump(QB, open(f'{OUT}/QB.json', 'w'), separators=(',', ':'))
print('qb partial games added:', added, '| cameos back to full games:', removed, '| QBs matched:', len(g2k))
