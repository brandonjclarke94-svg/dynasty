// Rookie comps library: every drafted QB/RB/WR/TE 2004-2023 with age at his first season, draft pick, and what he did in
// his first three seasons: points above that season's replacement (reference scoring), per team game (a bench season = 0).
const fs=require('fs'), vm=require('vm');
const h=fs.readFileSync(process.argv[2],'utf8'), js=h.slice(h.lastIndexOf('<script>')+8), eng=js.slice(0, js.indexOf('const {useState, useEffect, useMemo, useRef} = React;'));
const ctx={console,Math,Date,JSON,Object,Array,Number,String,isFinite,Set,Map}; vm.createContext(ctx); vm.runInContext(eng+'\nthis.E={DEF,REF,seasonPts,replacement};', ctx); const E=ctx.E;
const B=JSON.parse(fs.readFileSync('/home/claude/work/bt.json')), RC={...E.DEF, ...E.REF}, POS=['QB','RB','WR','TE'];
const R={}; for(let y=2004;y<=2025;y++){ const c=[]; for(const [k,s] of Object.entries(B.S)){ const p=B.P[k]; if(!p||!POS.includes(p.pos)) continue; const l=E.seasonPts(s[y],p.pos,RC); if(l&&l.g>=4) c.push({pos:p.pos,ppg:l.ppg}); } R[y]=E.replacement(c,RC).R; }
// season finish by total points at the position (reference scoring): a "hit" = a top-24 RB/WR or top-12 QB/TE season,
// a "star" = top-12 RB/WR or top-6 QB/TE, in his first three seasons
const FIN={}; for(let y=2004;y<=2025;y++){ FIN[y]={}; const by={QB:[],RB:[],WR:[],TE:[]}; for(const [k,s] of Object.entries(B.S)){ const p=B.P[k]; if(!p||!POS.includes(p.pos)) continue; const l=E.seasonPts(s[y],p.pos,RC); if(l&&l.g>0) by[p.pos].push([k,l.pts]); }
  for(const q of POS){ by[q].sort((a,b)=>b[1]-a[1]).forEach(([k],i)=>FIN[y][k]=i+1); } }
const HIT={QB:12,RB:24,WR:24,TE:12}, STAR={QB:6,RB:12,WR:12,TE:6};
const rows=[], names=[];
for(const [k,p] of Object.entries(B.P)){ if(!POS.includes(p.pos)||!p.dp||!p.dy||!p.bd||p.dy<2004||p.dy>2023) continue;
  const age=(Date.UTC(p.dy,8,1)-Date.parse(p.bd))/(365.25*864e5); let s=0, hit=0, star=0; const yrs=[];
  for(let j=0;j<3;j++){ const y=p.dy+j, l=E.seasonPts((B.S[k]||{})[y],p.pos,RC), G=y>=2021?17:16; const g=l?(l.gn||l.g):0, ppg=l&&g?l.pts/g:0, over=Math.max(0,ppg-R[y][p.pos]);
    s+=over*g/G; const f=FIN[y][k]; if(f && f<=HIT[p.pos]) hit=1; if(f && f<=STAR[p.pos]) star=1; }
  names.push(p.n); rows.push([POS.indexOf(p.pos), p.dy, +age.toFixed(1), p.dp, +(s/3).toFixed(2), names.length-1, hit, star]); }
fs.writeFileSync('rlib.json', JSON.stringify({rows,names}));
console.log(rows.length,'rookies');
// leave-one-class-out: comps (age + pick) vs pick alone, Spearman with the actual first-three-season number
const near=(a,pool,K=40)=>{ const d=pool.map(b=>[((a[2]-b[2])/1.0)**2+((Math.log(a[3])-Math.log(b[3]))/0.8)**2,b]).sort((x,y)=>x[0]-y[0]).slice(0,K), md=d[d.length>>1][0]; let sw=0,sv=0; d.forEach(([dd,b])=>{ const w=1/(md+dd+0.05); sw+=w; sv+=w*b[4]; }); return sv/sw; };
const rk=a=>{ const o=a.map((v,i)=>[v,i]).sort((x,y)=>x[0]-y[0]), r=new Array(a.length); o.forEach(([v,i],j)=>r[i]=j); return r; }, sp=(x,y)=>{ const a=rk(x),b=rk(y),n=x.length,m=(n-1)/2; let s=0,d=0; for(let i=0;i<n;i++){ s+=(a[i]-m)*(b[i]-m); d+=(a[i]-m)**2; } return s/d; };
for(let q=0;q<4;q++){ const xs=rows.filter(r=>r[0]===q), pred=[], pk=[], act=[], ag=[];
  xs.forEach(a=>{ pred.push(near(a, xs.filter(b=>b[1]!==a[1]))); pk.push(-a[3]); act.push(a[4]); });
  // within-class order is what a rookie list needs: average Spearman inside each class
  let sc=0, sk=0, n=0; for(let y=2004;y<=2023;y++){ const ii=xs.map((a,i)=>a[1]===y?i:-1).filter(i=>i>=0); if(ii.length<6) continue; sc+=sp(ii.map(i=>pred[i]),ii.map(i=>act[i])); sk+=sp(ii.map(i=>pk[i]),ii.map(i=>act[i])); n++; }
  console.log(POS[q], xs.length, 'all: comps', sp(pred,act).toFixed(3), 'pick', sp(pk,act).toFixed(3), '| within class: comps', (sc/n).toFixed(3), 'pick', (sk/n).toFixed(3), '| mean', (act.reduce((s,x)=>s+x,0)/act.length).toFixed(2), 'starter rate', (xs.filter(a=>a[6]).length/xs.length).toFixed(2)); }
