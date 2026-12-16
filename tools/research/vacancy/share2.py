import json, collections
C=json.load(open('cases.json'))
G=collections.defaultdict(list)
for c in C: G[(c['y'],c['tm'],c['P'],c['L'])].append(c)
for P in ('RB','WR','TE'):
    for rank in (0,1,2):
        num=den=0; pts=[]
        for key,cs in G.items():
            if key[2]!=P: continue
            cs=sorted(cs,key=lambda c:-c['o_with'])
            if len(cs)<=rank: continue
            c=cs[rank]; s_w=c['o_with']/c['T_with']; s_a=c['o_ab']/c['T_ab']; sL=c['shareL']
            num+=c['n_ab']*(s_a-s_w)*sL; den+=c['n_ab']*sL*sL  # least squares slope of gain vs starter share
            pts.append((s_w,s_a,sL,c['n_ab']))
        a=num/den; tw=sum(p[3] for p in pts)
        print(P,'teammate #',rank+1,f'picks up {100*a:.0f}% of the missing player\'s share', f'(his share before {100*sum(p[0]*p[3] for p in pts)/tw:.0f}%, after {100*sum(p[1]*p[3] for p in pts)/tw:.0f}%, missing player had {100*sum(p[2]*p[3] for p in pts)/tw:.0f}%)')
