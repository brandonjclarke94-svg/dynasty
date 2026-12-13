import pandas as pd,numpy as np
exec(open('bb1.py').read().split("if __name__")[0])
g=W.groupby(['player_id','season']).p.agg(['mean','count']).reset_index()
BAR=dict(QB=6.75,RB=4.75,WR=5.0,TE=3.25)
X=[]
for y in range(2021,2026):
    bo,sd=ecr('best-overall',y); o=bo.head(300).reset_index(drop=True)
    gy=g[g.season==y].set_index('player_id')
    wk=W[W.season==y]; piv=wk.pivot_table(index='player_id',columns='week',values='p',aggfunc='sum').reindex(columns=range(1,18)).fillna(0)
    rng=np.random.default_rng(y); base=np.arange(len(o))+1.0
    for s in range(60):
        oo=np.argsort(base*np.exp(rng.normal(0,0.18,len(base)))); avail=list(oo); rost=[[] for _ in range(12)]; cnt=[dict(QB=0,RB=0,WR=0,TE=0) for _ in range(12)]
        for r in range(18):
            for t in (range(12) if r%2==0 else range(11,-1,-1)):
                for i,j in enumerate(avail):
                    q=o.pos[j]
                    if cnt[t][q]<CAP[q]: rost[t].append(j); cnt[t][q]+=1; avail.pop(i); break
        for t in range(12):
            js=rost[t]; pos=[o.pos[j] for j in js]
            v=np.array([max(0,(gy.loc[o.g[j],'mean']-BAR[o.pos[j]])*gy.loc[o.g[j],'count']) if o.g[j] in gy.index else 0 for j in js])
            P=np.array([piv.loc[o.g[j]].values if o.g[j] in piv.index else np.zeros(17) for j in js])
            # starters by value: 1QB 2RB 3WR 1TE 1FLEX
            idx=np.argsort(-v); need=dict(SLOTS); st=set()
            for i in idx:
                if need[pos[i]]>0: need[pos[i]]-=1; st.add(i)
            for i in idx:
                if i not in st and pos[i]!='QB' and need['FLEX']>0: need['FLEX']-=1; st.add(i)
            X.append((lineup(P,pos).sum(), sum(v[i] for i in st), sum(v[i] for i in range(len(js)) if i not in st)))
X=np.array(X); import statsmodels.api as sm
m=sm.OLS(X[:,0],sm.add_constant(X[:,1:])).fit(); print(m.params, m.tvalues, 'bench/starter weight ratio %.2f'%(m.params[2]/m.params[1]))
m2=sm.OLS(X[:,0],sm.add_constant(X[:,1])).fit(); print('starters only R2 %.3f, with bench %.3f'%(m2.rsquared,m.rsquared))
