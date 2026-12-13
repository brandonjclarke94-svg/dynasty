import pandas as pd,numpy as np
from scipy.stats import spearmanr
import statsmodels.api as sm
S=pd.read_csv('sim.csv'); W=pd.read_parquet('weekly.parquet')
g=W.groupby(['player_id','season']).p.agg(['mean','std','count','sum']).reset_index()
g.columns=['g','y','ppg','sd','gp','tot']
S=S.merge(g,on=['g','y'],how='left')
pr=g.copy(); pr['y']+=1; pr.columns=['g','y','ppg0','sd0','gp0','tot0']
S=S.merge(pr,on=['g','y'],how='left')
s=S[(S.rostered>0.5)]
print('n',len(s))
print('== rank corr with real best-ball value, by year (rostered>50%, both ranks)')
for y,d in s.dropna(subset=['rd_ecr']).groupby('y'):
    print(y, len(d), 'BB experts %.3f'%spearmanr(d.bbv,-d.bb_ecr)[0], 'redraft experts %.3f'%spearmanr(d.bbv,-d.rd_ecr)[0])
# same-season mechanism: given total points, does weekly sd add best-ball value?
print('== same season: bbv ~ total + sd, per position')
for q,d in s.dropna(subset=['tot','sd']).groupby('pos'):
    d=d[d.gp>=6]; X=sm.add_constant(d[['tot','sd']]); m=sm.OLS(d.bbv,X).fit(); print(q,len(d), 'pts/each extra pt of sd: %.2f (t=%.1f)'%(m.params.sd,m.tvalues.sd), 'tot coef %.2f'%m.params.tot)
# persistence of sd given ppg, 2013-2025 all players gp>=8 both years
a=g[g.gp>=8].copy(); b=a.copy(); b['y']-=1
m=a.merge(b,on=['g','y'],suffixes=('','_n'))
pos=W.drop_duplicates('player_id').set_index('player_id').position
m['pos']=m.g.map(pos)
print('== does excess volatility repeat next year? (sd beyond what ppg explains)')
for q,d in m.groupby('pos'):
    r1=sm.OLS(d.sd,sm.add_constant(d.ppg)).fit().resid; r2=sm.OLS(d.sd_n,sm.add_constant(d.ppg_n)).fit().resid
    print(q,len(d),'corr %.2f'%np.corrcoef(r1,r2)[0,1], ' cv corr %.2f'%np.corrcoef(d.sd/d.ppg,d.sd_n/d.ppg_n)[0,1])
S.to_csv('sim2.csv',index=False)
