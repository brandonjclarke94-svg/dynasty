#!/usr/bin/env python3
"""This season's NFL schedule with betting lines, for the board's Streamers view.
Usage: python3 tools/make_sched.py <nflverse games.csv> <out.json>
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
json.dump({'season': season, 'at': int(time.time() * 1000), 'games': games}, open(out, 'w'), separators=(',', ':'))
print('schedule:', season, len(games), 'games')
