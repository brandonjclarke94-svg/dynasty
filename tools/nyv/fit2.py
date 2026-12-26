import json, math, statistics as st, collections
import sys
INP=sys.argv[1] if len(sys.argv)>1 else 'recs.json'; OUT=sys.argv[2] if len(sys.argv)>2 else 'nyv_model.json'
A=json.load(open(INP))
def band(a): return '<23' if a<23 else '23-25' if a<25 else '25-27' if a<27 else '27-29' if a<29 else '29-31' if a<31 else '31+'
def tier(x): return 'top' if x['prank']<=12 else 'mid' if x['prank']<=36 else 'low'
def yr1(x): return 1 if x['dy'] and x['dy']==x['Y'] else 2 if x['dy'] and x['dy']==x['Y']-1 else 0
def lr(x): return math.log((x['act']+5)/(x['v0']+5))
def feats(x): return [(x['pos'],band(x['age'])), (x['pos'],tier(x)), (x['pos'],'yr%d'%yr1(x))]
YRS=sorted(set(x['Y'] for x in A))
def fit(train, K=20):
    # additive effects on the log change, fitted by backfitting with shrinkage toward 0
    mu=st.median([lr(x) for x in train]); eff=[collections.defaultdict(float) for _ in range(3)]
    for it in range(8):
        for f in range(3):
            acc=collections.defaultdict(list)
            for x in train:
                r=lr(x)-mu-sum(eff[g][feats(x)[g]] for g in range(3) if g!=f); acc[feats(x)[f]].append(r)
            eff[f]=collections.defaultdict(float,{k:sum(v)/(len(v)+K) for k,v in acc.items()})
    return mu, eff
def pred(m,x): mu,eff=m; return mu+sum(eff[g][feats(x)[g]] for g in range(3))
def rk(a):
    s=sorted(range(len(a)),key=lambda i:a[i]); r=[0]*len(a)
    for i,j in enumerate(s): r[j]=i
    return r
def corr(a,b):
    n=len(a); ma=sum(a)/n; mb=sum(b)/n
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
tot={'no':0,'proj':0,'emp':0,'n':0}; cs=[]; cp=[]
for Y in YRS:
    tr=[x for x in A if x['Y']!=Y]; te=[x for x in A if x['Y']==Y]; m=fit(tr)
    e=[math.exp(pred(m,x))*(x['v0']+5)-5 for x in te]
    no=sum(abs(x['v0']-x['act']) for x in te)/len(te); pj=sum(abs(x['pred']-x['act']) for x in te)/len(te); em=sum(abs(p-x['act']) for p,x in zip(e,te))/len(te)
    c=corr(rk([pred(m,x) for x in te]), rk([lr(x) for x in te])); c0=corr(rk([math.log((x['pred']+5)/(x['v0']+5)) for x in te]), rk([lr(x) for x in te]))
    cs.append(c); cp.append(c0)
    print(Y,'| avg miss: no change %.1f, projection %.1f, measured %.1f | who drops most, rank corr: projection %.2f, measured %.2f'%(no,pj,em,c0,c))
    for k,v in (('no',no),('proj',pj),('emp',em)): tot[k]+=v
print('AVERAGE no change %.1f, projection %.1f, measured %.1f | rank corr projection %.2f, measured %.2f'%(tot['no']/len(YRS),tot['proj']/len(YRS),tot['emp']/len(YRS),sum(cp)/len(cp),sum(cs)/len(cs)))
m=fit(A); mu,eff=m
print('overall median change: %.0f%%'%(100*(math.exp(mu)-1)))
for g,name in enumerate(['age','tier','years in NFL']):
    print('--',name); print({'%s %s'%k: '%+.0f%%'%(100*(math.exp(v)-1)) for k,v in sorted(eff[g].items())})
json.dump({'mu':mu,'eff':[{('|'.join(k)):v for k,v in e.items()} for e in eff]},open(OUT,'w'))
