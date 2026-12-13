import pandas as pd, numpy as np, json, sys
from scipy.stats import spearmanr
R='/home/claude/work/btnew/raw/'
W=[]
for y in range(2012,2026):
    d=pd.read_csv(R+f'week_{y}.csv',usecols=['player_id','player_display_name','position','season','week','season_type','fantasy_points_ppr'])
    d=d[(d.season_type=='REG')&(d.week<=17)&d.position.isin(['QB','RB','WR','TE'])]
    W.append(d)
W=pd.concat(W).rename(columns={'fantasy_points_ppr':'p'})
W.to_parquet('/home/claude/work/bb/weekly.parquet')
ids=pd.read_csv(R+'db_playerids.csv',usecols=['fantasypros_id','gsis_id']).dropna()
fp2g=dict(zip(ids.fantasypros_id.astype(int).astype(str),ids.gsis_id))
E=pd.read_parquet(R+'db_fpecr.parquet',columns=['page_type','id','player','pos','ecr','scrape_date'])
E['scrape_date']=E.scrape_date.astype(str)
def ecr(pt,y):
    e=E[(E.page_type==pt)&(E.scrape_date<f'{y}-09-05')&(E.scrape_date>=f'{y}-06-01')&E.pos.isin(['QB','RB','WR','TE'])]
    sd=e.scrape_date.max(); e=e[e.scrape_date==sd].sort_values('ecr')
    e=e.assign(g=e.id.astype(str).map(fp2g)).dropna(subset=['g'])
    return e[['g','pos','ecr','player']].reset_index(drop=True), sd
SLOTS=dict(QB=1,RB=2,WR=3,TE=1,FLEX=1)
CAP=dict(QB=3,RB=7,WR=9,TE=3)
def lineup(P,pos):  # P: n x weeks, pos list -> weekly total
    tot=np.zeros(P.shape[1]); rest=[]
    for q in ['QB','RB','WR','TE']:
        m=np.array([x==q for x in pos]); 
        if not m.any(): continue
        s=-np.sort(-P[m],axis=0); k=SLOTS[q]
        tot+=s[:k].sum(0)
        if q!='QB' and s.shape[0]>k: rest.append(s[k:])
    if rest:
        r=-np.sort(-np.vstack(rest),axis=0); tot+=r[:SLOTS['FLEX']].sum(0)
    return tot
def sim(y, order, nsim=200, teams=12, rounds=18, seed=0):
    rng=np.random.default_rng(seed+y)
    wk=W[W.season==y]; piv=wk.pivot_table(index='player_id',columns='week',values='p',aggfunc='sum').reindex(columns=range(1,18)).fillna(0)
    PM={g:piv.loc[g].values if g in piv.index else np.zeros(17) for g in order.g}
    marg={g:[] for g in order.g}; drafted={g:0 for g in order.g}
    base=np.arange(len(order))+1.0
    for s in range(nsim):
        o=np.argsort(base*np.exp(rng.normal(0,0.18,len(base))))
        avail=list(o); rost=[[] for _ in range(teams)]; cnt=[dict(QB=0,RB=0,WR=0,TE=0) for _ in range(teams)]
        for r in range(rounds):
            seq=range(teams) if r%2==0 else range(teams-1,-1,-1)
            for t in seq:
                for i,j in enumerate(avail):
                    q=order.pos[j]
                    if cnt[t][q]<CAP[q]: rost[t].append(j); cnt[t][q]+=1; avail.pop(i); break
        for t in range(teams):
            js=rost[t]; P=np.array([PM[order.g[j]] for j in js]); pos=[order.pos[j] for j in js]
            full=lineup(P,pos).sum()
            for a,j in enumerate(js):
                m=np.ones(len(js),bool); m[a]=False
                marg[order.g[j]].append(full-lineup(P[m],[pos[b] for b in range(len(js)) if b!=a]).sum())
    return {g:(np.mean(v) if v else np.nan, len(v)/nsim) for g,v in marg.items()}
if __name__=='__main__':
    out=[]
    for y in range(2021,2026):
        bo,sd=ecr('best-overall',y); ro,sd2=ecr('redraft-overall',y)
        print(y,sd,len(bo),sd2,len(ro),flush=True)
        res=sim(y,bo.head(260))
        rr=dict(zip(ro.g,ro.ecr))
        for i,x in bo.head(260).iterrows():
            m,f=res[x.g]; out.append(dict(y=y,g=x.g,player=x.player,pos=x.pos,bb_ecr=x.ecr,rd_ecr=rr.get(x.g,np.nan),bbv=m,rostered=f))
    pd.DataFrame(out).to_csv('/home/claude/work/bb/sim.csv',index=False)
