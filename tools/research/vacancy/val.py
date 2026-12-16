import json, collections
C=json.load(open('cases.json'))
G=collections.defaultdict(list)
for c in C: G[(c['y'],c['tm'],c['P'],c['L'])].append(c)
PPO={P:sum(c['pw'] for c in C if c['P']==P and c['y']<=2019)/sum(c['ow'] for c in C if c['P']==P and c['y']<=2019) for P in ('RB','WR','TE')}
A={'RB':[0.51,0.41],'WR':[0.15,0.19],'TE':[0.16,0.21]}
for P in ('RB','WR','TE'):
  for k in (20,80):
    e=e0=W=b=0
    for key,cs in G.items():
        if key[2]!=P or key[0]<2020: continue
        cs=sorted(cs,key=lambda c:-c['o_with'])
        for r,c in enumerate(cs[:2]):
            s_w=c['o_with']/c['T_with']; ppo=(c['pw']+k*PPO[P])/(c['ow']+k)
            pred=(s_w+A[P][r]*c['shareL'])*c['T_with']*ppo; wt=c['n_ab']
            e+=wt*abs(pred-c['p_ab']); e0+=wt*abs(c['p_with']-c['p_ab']); b+=wt*(pred-c['p_ab']); W+=wt
    print(P,'k',k,f'top-2 teammates, 2020-25: miss by {e/W:.2f} ppg vs {e0/W:.2f} now; bias {b/W:+.2f}')
