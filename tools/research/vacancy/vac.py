# When a team's lead player at a position misses games mid-season, how much of his work goes to each teammate, and how
# well do the teammates score? Weekly nflverse data 2012-2025, regular season.
import csv, collections, math, json, sys
POSG = {'RB':('RB',), 'WR':('WR','TE'), 'TE':('WR','TE')}
rows=[]
for y in range(2012,2026):
    for r in csv.DictReader(open(f'/home/claude/work/bt_raw/week_{y}.csv',encoding='utf-8')):
        if r['season_type']!='REG': continue
        f=lambda k: float(r[k] or 0)
        rows.append(dict(y=y,w=int(r['week']),pid=r['player_id'],n=r['player_display_name'],pos=r['position'],tm=r['team'],
          car=f('carries'),tg=f('targets'),ppr=f('fantasy_points_ppr')))
by=collections.defaultdict(list)
for r in rows: by[(r['y'],r['tm'])].append(r)
cases=[]
for (y,tm),R in by.items():
    weeks=sorted({r['w'] for r in R})
    for P in ('RB','WR','TE'):
        grp=[r for r in R if r['pos'] in (('RB',) if P=='RB' else ('WR','TE'))]
        opp=lambda r: r['car']+r['tg'] if P=='RB' else r['tg']
        tot={w:sum(opp(r) for r in grp if r['w']==w) for w in weeks}
        pw=collections.defaultdict(dict)
        for r in grp: pw[r['pid']][r['w']]=r
        for L,g in pw.items():
            if next(iter(g.values()))['pos']!=P: continue
            played=[w for w in weeks if w in g and opp(g[w])>0]
            if len(played)<4: continue
            # absences: team weeks after his 4th game where he has no touches, in runs
            first4=played[3]
            ab=[w for w in weeks if w>first4 and not (w in g and opp(g[w])>0)]
            if not ab: continue
            with_w=[w for w in played if w<ab[0]]
            if len(with_w)<4: continue
            shareL=sum(opp(g[w]) for w in with_w)/max(1,sum(tot[w] for w in with_w))
            if shareL < (0.45 if P=='RB' else 0.2): continue
            Lopp=sum(opp(g[w]) for w in with_w)/len(with_w)
            ab=[w for w in ab if w not in with_w][:8]
            for X,gx in pw.items():
                if X==L: continue
                pos=next(iter(gx.values()))['pos']
                if P=='RB' and pos!='RB': continue
                if P!='RB' and pos not in ('WR','TE'): continue
                o_with=sum(opp(gx[w]) for w in with_w if w in gx)/len(with_w)
                p_with=sum(gx[w]['ppr'] for w in with_w if w in gx)/len(with_w)
                ow=sum(opp(gx[w]) for w in with_w if w in gx); pw_=sum(gx[w]['ppr'] for w in with_w if w in gx)
                # absence games he played in (on the team that week)
                aw=[w for w in ab if w in gx]
                if not aw: continue
                o_ab=sum(opp(gx[w]) for w in aw)/len(aw); p_ab=sum(gx[w]['ppr'] for w in aw)/len(aw)
                T_with=sum(tot[w] for w in with_w)/len(with_w); T_ab=sum(tot[w] for w in aw)/len(aw)
                cases.append(dict(T_with=T_with,T_ab=T_ab,y=y,tm=tm,P=P,L=g[played[0]]['n'],Lpos=P,X=gx[aw[0]]['n'],Xpos=pos,Lopp=Lopp,shareL=shareL,o_with=o_with,p_with=p_with,ow=ow,pw=pw_,o_ab=o_ab,p_ab=p_ab,n_ab=len(aw),n_with=len(with_w)))
json.dump(cases,open('cases.json','w'))
print(len(cases), collections.Counter(c['P'] for c in cases))
