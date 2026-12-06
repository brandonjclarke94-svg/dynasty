#!/usr/bin/env python3
"""Market history for the player-card value chart: each player's position rank over time with the experts
(FantasyPros dynasty ECR via DynastyProcess, superflex and 1QB) and with FantasyCalc (public trade values, from
this repository's own daily fc.json commits).
Usage: python3 tools/make_mkthist.py <db_fpecr.parquet> <data.json> <out.json>   (run inside the repo, full git history)
Out: {at, ecr: {dates, rows: {key: [sf ranks..., 1qb ranks...]}}, fc: {dates, rows: {...}}}; 0 = not ranked."""
import json, re, sys, subprocess, unicodedata, datetime, time
import pyarrow.parquet as pq
pq_path, data_path, out_path = sys.argv[1:4]
D = json.load(open(data_path))
pos_of = {k: q for q in ['QB', 'RB', 'WR', 'TE'] for k in (D.get(q) or {}).get('rows', {})}
def norm(n):
    n = unicodedata.normalize('NFKD', str(n)).encode('ascii', 'ignore').decode().lower()
    n = re.sub(r'\b(jr|sr|ii|iii|iv|v)\b\.?', '', n); return re.sub(r'[^a-z]', '', n)
season = (D.get('meta') or {}).get('season') or datetime.date.today().year
# ---- experts: the dates the chart needs (mid-January after each of the last 3 seasons, then every scrape this season)
t = pq.read_table(pq_path, columns=['mergename', 'pos', 'ecr', 'ecr_type', 'scrape_date']).to_pandas()
t = t[t.ecr_type.isin(['dsf', 'do']) & t.pos.isin(['QB', 'RB', 'WR', 'TE'])]
t['d'] = t.scrape_date.astype(str).str[:10]
alld = sorted(t.d.unique())
want = []
for Y in (season - 3, season - 2, season - 1):
    c = [d for d in alld if d >= f'{Y+1}-01-08'];  want += c[:1]
want += [d for d in alld if d >= f'{season}-08-25']
want = sorted(set(want))
t = t[t.d.isin(want)]
t['k'] = t.mergename.map(norm)
t = t[t.k.map(lambda k: k in pos_of) & (t.k.map(lambda k: pos_of.get(k)) == t.pos)]
t['pr'] = t.groupby(['d', 'ecr_type', 'pos']).ecr.rank(method='first').astype(int)
E = {}
idx = {d: i for i, d in enumerate(want)}
for r in t.itertuples():
    a = E.setdefault(r.k, [0] * (2 * len(want)))
    a[idx[r.d] + (0 if r.ecr_type == 'dsf' else len(want))] = int(r.pr)
E = {k: a for k, a in E.items() if 0 < min([x for x in a if x] or [999]) <= 120}
# ---- FantasyCalc: every committed fc.json in this repository's history (one per day)
sl = (D.get('slmap') or {}).get('m') or {}
log = subprocess.run(['git', 'log', '--format=%H %ad', '--date=short', '--', 'fc.json'], capture_output=True, text=True).stdout.split('\n')
snaps = {}
for line in log:
    if not line.strip(): continue
    h, d = line.split()
    if d in snaps: continue
    try: snaps[d] = json.loads(subprocess.run(['git', 'show', f'{h}:fc.json'], capture_output=True, text=True).stdout)
    except Exception: pass
fd = sorted(snaps); F = {}
for i, d in enumerate(fd):
    for j, fk in enumerate(['2-12-1', '1-12-1']):
        v = (snaps[d].get('v') or {}).get(fk) or {}
        by = {}
        for sid, val in v.items():
            k = sl.get(str(sid)); q = pos_of.get(k)
            if k and q and not (by.get(q, {}).get(k, -1) > val): by.setdefault(q, {})[k] = val
        for q, m in by.items():
            for n, k in enumerate(sorted(m, key=lambda x: -m[x])):
                F.setdefault(k, [0] * (2 * len(fd)))[i + j * len(fd)] = n + 1
F = {k: a for k, a in F.items() if 0 < min([x for x in a if x] or [999]) <= 120}
json.dump({'at': int(time.time() * 1000), 'season': season, 'ecr': {'dates': want, 'rows': E}, 'fc': {'dates': fd, 'rows': F}}, open(out_path, 'w'), separators=(',', ':'))
print('market history:', len(want), 'expert dates,', len(E), 'players;', len(fd), 'FantasyCalc dates,', len(F), 'players')
