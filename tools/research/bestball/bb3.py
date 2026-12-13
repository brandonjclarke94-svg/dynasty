import pandas as pd,numpy as np
exec(open('bb1.py').read().split("if __name__")[0])
g=W.groupby(['player_id','season']).p.agg(['mean','count']).reset_index(); pos=W.drop_duplicates('player_id').set_index('player_id').position; g['pos']=g.player_id.map(pos)
def lineup_m(P,A,pos,pr):  # managed: per week start best by preseason rank pr (lower better) among available
    tot=np.zeros(P.shape[1])
    for w in range(P.shape[1]):
        av=[i for i in range(len(pos)) if A[i,w]]; av.sort(key=lambda i:pr[i]); used=set(); 
        need=dict(SLOTS)
        for i in av:
            q=pos[i]
            if need.get(q,0)>0: need[q]-=1; used.add(i); tot[w]+=P[i,w]
        for i in av:
            if i in used or pos[i]=='QB': continue
            if need['FLEX']>0: need['FLEX']-=1; used.add(i); tot[w]+=P[i,w]
    return tot
def sim2(y, order, nsim=60, teams=12, rounds=18):
    rng=np.random.default_rng(7+y)
    wk=W[W.season==y]; piv=wk.pivot_table(index='player_id',columns='week',values='p',aggfunc='sum').reindex(columns=range(1,18))
    PM={x:(piv.loc[x].fillna(0).values, piv.loc[x].notna().values) if x in piv.index else (np.zeros(17),np.zeros(17,bool)) for x in order.g}
    mb={x:[] for x in order.g}; mm={x:[] for x in order.g}; base=np.arange(len(order))+1.0
    for s in range(nsim):
        o=np.argsort(base*np.exp(rng.normal(0,0.18,len(base)))); avail=list(o); rost=[[] for _ in range(teams)]; cnt=[dict(QB=0,RB=0,WR=0,TE=0) for _ in range(teams)]
        for r in range(rounds):
            for t in (range(teams) if r%2==0 else range(teams-1,-1,-1)):
                for i,j in enumerate(avail):
                    q=order.pos[j]
                    if cnt[t][q]<CAP[q]: rost[t].append(j); cnt[t][q]+=1; avail.pop(i); break
        for t in range(teams):
            js=rost[t]; P=np.array([PM[order.g[j]][0] for j in js]); A=np.array([PM[order.g[j]][1] for j in js]); ps=[order.pos[j] for j in js]; pr=[j for j in js]
            fb=lineup(P,ps).sum(); fm=lineup_m(P,A,ps,pr).sum()
            for a,j in enumerate(js):
                m=np.ones(len(js),bool); m[a]=False; p2=[ps[b] for b in range(len(js)) if b!=a]
                mb[order.g[j]].append(fb-lineup(P[m],p2).sum()); mm[order.g[j]].append(fm-lineup_m(P[m],A[m],p2,[pr[b] for b in range(len(js)) if b!=a]).sum())
    return {x:(np.mean(mb[x]) if mb[x] else np.nan, np.mean(mm[x]) if mm[x] else np.nan, len(mb[x])/nsim) for x in order.g}
rows=[]
for y in range(2021,2026):
    bo,sd=ecr('best-overall',y); o=bo.head(300).reset_index(drop=True); r=sim2(y,o)
    for i,x in o.iterrows(): rows.append((y,x.g,x.pos,*r[x.g]))
d=pd.DataFrame(rows,columns=['y','g','pos','bb','mg','f']).merge(g.rename(columns={'player_id':'g','season':'y'}),on=['g','y','pos'])
d=d[(d.f>0.5)]; d.to_csv('sim3.csv',index=False)
for q in ['QB','RB','WR','TE']:
    e=d[d.pos==q]
    for col in ['bb','mg']:
        best=max(((np.corrcoef(e['count']*np.maximum(0,e['mean']-R),e[col])[0,1]**2,R) for R in np.arange(1,22,0.25)))
        ks=[int((np.sort(g[(g.season==y)&(g.pos==q)&(g['count']>=3)]['mean'].values)>best[1]).sum()) for y in range(2021,2026)]
        print(q,col,'bar %.2f rank %.0f R2 %.3f'%(best[1],np.mean(ks),best[0]))
    print(q,'top-12 avg value best ball %.0f vs managed %.0f; ranks 25-36 %.0f vs %.0f'%(*[e.sort_values('mean',ascending=False)[c].iloc[:12].mean() for c in ['bb','mg']],*[e.sort_values('mean',ascending=False)[c].iloc[24:36].mean() for c in ['bb','mg']]))
