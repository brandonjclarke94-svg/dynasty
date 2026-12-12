#!/usr/bin/env python3
"""Is a running back's college receiving share becoming a real signal? (set up Dec 12 2026)
For each drafted RB class, how his best college season's share of team receiving yards relates to his NFL PPR points over his
first two seasons, beyond what his draft slot predicts (rank correlation, + = more college receiving went with more NFL points).
Dec 2026 finding: on points above replacement 2021-24 mostly positive, but on total PPR points 2021-24 flat or negative, so
the signal depended on the measure: not added. Re-checked each February when a new class has two NFL seasons.
Usage: python3 tools/research/rb_recv_check.py WORKDIR   (downloads nflverse and cfbfastR data; a few minutes)"""
import sys, os, re, io, urllib.request, csv, json
import pandas as pd, numpy as np
from scipy.stats import spearmanr
W = sys.argv[1] if len(sys.argv) > 1 else 'rbchk'; os.makedirs(W, exist_ok=True)
def fetch(url, name):
    p = os.path.join(W, name)
    if not os.path.exists(p):
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'dvb'}), timeout=300) as r: open(p, 'wb').write(r.read())
    return p
NV = 'https://github.com/nflverse/nflverse-data/releases/download/'
CF = 'https://raw.githubusercontent.com/sportsdataverse/cfbfastR-data/main/player_stats/parquet/player_stats_{}.parquet'
nm = lambda s: re.sub(r'[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', str(s).lower().replace('.', '')))
tm = lambda s: re.sub(r'[^a-z]', '', str(s).lower().replace('state', 'st'))
P = pd.read_csv(fetch(NV + 'players/players.csv', 'players.csv'), dtype=str)
P = P[(P.position == 'RB') & P.draft_year.notna() & P.draft_pick.notna()].copy(); P['dy'] = P.draft_year.astype(int); P['dp'] = P.draft_pick.astype(float)
games = pd.read_csv(fetch(NV + 'schedules/games.csv', 'games.csv'), low_memory=False)
reg = games[games.game_type == 'REG']; done = [y for y, g in reg.groupby('season') if g.result.notna().all()]; last = max(done)
# two outcome measures, because they disagree (Dec 2026): total PPR points, and points above a replacement starter (the RB30
# season in PPR, about the last starter in a 12-team league): only startable seasons count toward the second
pts = {}; par = {}
for y in range(2017, last + 1):
    r = pd.read_csv(fetch(f'{NV}stats_player/stats_player_reg_{y}.csv', f'reg_{y}.csv'), low_memory=False, usecols=['player_id', 'position', 'fantasy_points_ppr'])
    s = r.groupby(['player_id', 'position']).fantasy_points_ppr.sum().reset_index(); rep = s[s.position == 'RB'].fantasy_points_ppr.nlargest(30).min()
    for pid, v in zip(s.player_id, s.fantasy_points_ppr): pts[(pid, y)] = v; par[(pid, y)] = max(0, v - rep)
# college receiving: share of team receiving yards, best season, from cfbfastR play-level player stats
rows = []
for y in range(2014, last):
    d = pd.read_parquet(fetch(CF.format(y), f'cfb_{y}.parquet'), columns=['team', 'reception_player', 'reception_player_id', 'reception_yds'])
    t = d.groupby('team').reception_yds.sum(); a = d[d.reception_player_id.notna()].groupby(['reception_player_id', 'reception_player', 'team']).reception_yds.sum().reset_index()
    a['share'] = a.reception_yds / a.team.map(t).clip(lower=1); a['season'] = y; rows.append(a)
C = pd.concat(rows); C['k'] = C.reception_player.map(nm); C['tk'] = C.team.map(tm); G = C.groupby('k')
out = []
for r in P[(P.dy >= 2017) & (P.dy <= last - 1)].itertuples():
    k = nm(r.display_name)
    if k not in G.groups: continue
    c = G.get_group(k); c = c[(c.season < r.dy) & (c.season >= r.dy - 6)]
    if c.empty: continue
    ct = tm(r.college_name); m = c[c.tk.str[:5] == ct[:5]]; c = m if len(m) else c
    t2 = sum(max(0, pts.get((r.gsis_id, r.dy + i), 0)) for i in (0, 1)); a2 = sum(par.get((r.gsis_id, r.dy + i), 0) for i in (0, 1))
    out.append({'n': r.display_name, 'dy': r.dy, 'dp': r.dp, 'share': c.share.max(), 'tot': np.log1p(t2), 'par': np.log1p(a2)})
X = pd.DataFrame(out); X['ldp'] = np.log(X.dp)
res = {}
for col, lab in [('par', 'above replacement, first two seasons'), ('tot', 'total points, first two seasons')]:
    b = np.polyfit(X.ldp, X[col], 1); X['r_' + col] = X[col] - np.polyval(b, X.ldp)
    res[lab] = {int(Y): round(float(spearmanr(g.share, g['r_' + col]).correlation), 2) for Y, g in X.groupby('dy') if len(g) >= 10}
print(json.dumps({'classes': sorted(int(x) for x in X.dy.unique()), 'n_per_class': X.groupby('dy').size().to_dict(), 'link_beyond_draft_slot': res}, indent=1, default=int))
A = res['above replacement, first two seasons']; T = res['total points, first two seasons']; newest = max(A)
recent = [Y for Y in A if Y >= 2021]; okA = sum(A[Y] > 0 for Y in recent); okT = sum(T[Y] > 0 for Y in recent)
good = A[newest] > 0.15 and okA >= len(recent) - 1 and T[newest] > 0
print('VERDICT:', 'worth testing in the rookie rankings' if good else 'not yet: keep watching',
      f'(newest class {newest}: {A[newest]:+.2f} above replacement, {T[newest]:+.2f} total; 2021+ positive in {okA} of {len(recent)} above replacement, {okT} of {len(recent)} on total points)')
