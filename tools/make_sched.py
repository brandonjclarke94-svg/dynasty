#!/usr/bin/env python3
"""This season's NFL schedule with betting lines, for the board's Streamers view.
Usage: python3 tools/make_sched.py <nflverse games.csv> <out.json> [stats_team_week_<season>.csv]
Writes {"season", "at", "games": [[week, gameday, away, home, spread_line, total_line, away_score, home_score], ...]}
(regular season only; spread_line is the home team's margin as favourite, as nflverse gives it; missing numbers are null)."""
import csv, json, sys, time
src, out = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(src, encoding='utf-8')))
season = max(int(r['season']) for r in rows if r['game_type'] == 'REG')
num = lambda x: float(x) if x not in ('', 'NA', None) else None
games = [[int(r['week']), r['gameday'], r['away_team'], r['home_team'], num(r['spread_line']), num(r['total_line']), num(r['away_score']), num(r['home_score'])]
         for r in rows if r['game_type'] == 'REG' and int(r['season']) == season]
if len(games) < 200: raise SystemExit('schedule looks incomplete: %d games' % len(games))
doc = {'season': season, 'at': int(time.time() * 1000), 'games': games}
# optional: each team's pass attempts and carries per week (nflverse team stats), for exact usage shares
if len(sys.argv) > 3:
    try:
        team = {}
        for r in csv.DictReader(open(sys.argv[3], encoding='utf-8')):
            if r.get('season_type') == 'REG' and int(r['season']) == season:
                team.setdefault(r['team'], {})[r['week']] = [int(float(r['attempts'] or 0)), int(float(r['carries'] or 0))]
        doc['team'] = team; print('team weeks:', sum(len(v) for v in team.values()))
    except Exception as e: print('team stats skipped:', e)
json.dump(doc, open(out, 'w'), separators=(',', ':'))
print('schedule:', season, len(games), 'games')
