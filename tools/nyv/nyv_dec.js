// Value a year from now: predicted from each player's season-by-season projection (drop this season, every later season one
// year closer, conditional on still playing), checked against the board's actual value 12 months later. 2018-2024, superflex
// 12-team PPR, dynasty board (formula engine on nflverse stats, as the page builds it without live expert/market inputs).
const fs=require('fs'), vm=require('vm');
const page=process.argv[2], h=fs.readFileSync(page,'utf8'), js=h.slice(h.lastIndexOf('<script>')+8), eng=js.slice(0, js.indexOf('const {useState, useEffect, useMemo, useRef} = React;'));
const ctx={console,Math,Date,JSON,Object,Array,Number,String,isFinite,Set,Map}; vm.createContext(ctx); vm.runInContext(eng+'\nthis.E={rankAll,DEF,PV};', ctx); const E=ctx.E;
const B=JSON.parse(fs.readFileSync('/home/claude/work/bt.json'));
const YR=365.25*864e5, aug=Y=>Date.UTC(Y,11,24,12);   // December version: Dec 24, this season's games through week 15
const mk=(Y)=>{ const t=aug(Y), P=[]; for(const [pid,p] of Object.entries(B.P)){ if(p.dy && p.dy>Y) continue; if(!p.bd) continue; const s0=B.S[pid]||{}, s={}; for(const y in s0) if(+y<=Y-1) s[y]=s0[y]; const w0=(B.W[Y]||{})[pid]||{}, wk={}; let cur=null; for(const w in w0) if(+w<=15){ wk[w]=w0[w]; if(!cur) cur=new Array(16).fill(0); w0[w].forEach((v,i)=>cur[i]+=v); } if(cur) s[Y]=cur;
  if(![Y,Y-1,Y-2,Y-3].some(y=>s[y]&&s[y][0]>0) && !(p.dy && p.dy>=Y-1 && p.dp)) continue;
  const e=(B.E[Y]||{})[pid]; P.push({k:pid,n:p.n,pos:p.pos,age:(t-Date.parse(p.bd))/YR,ad:t,dp:p.dp||null,dy:p.dy||null,s,wk,ecr:e?[e[0],e[1],null]:null}); } return {t,P}; };
const cfg=over=>({...E.DEF, teams:12, qb:1, rb:2, wr:3, te:1, flex:1, sf:1, ppr:1, league:'dynasty', ...over});
const rk=a=>{ const idx=a.map((v,i)=>[v,i]).sort((x,y)=>x[0]-y[0]), r=new Array(a.length); let i=0; while(i<idx.length){ let j=i; while(j+1<idx.length&&idx[j+1][0]===idx[i][0]) j++; for(let k=i;k<=j;k++) r[idx[k][1]]=(i+j)/2; i=j+1; } return r; };
const pear=(x,y)=>{ const n=x.length, mx=x.reduce((a,b)=>a+b,0)/n, my=y.reduce((a,b)=>a+b,0)/n; let a=0,b=0,d=0; for(let i=0;i<n;i++){ a+=(x[i]-mx)*(y[i]-my); b+=(x[i]-mx)**2; d+=(y[i]-my)**2; } return a/Math.sqrt(b*d); };
const sp=(x,y)=>pear(rk(x),rk(y));
const m1=r=>{ const y=r.st&&r.st.yrs; if(!y||y.length<2) return 0; const tot=y.reduce((a,x)=>a+x.yv,0); if(!(tot>0)) return 1; let s=0; for(let j=1;j<y.length;j++) s+=y[j].yv; return s/(E.PV[r.pos].d*y[1].surv)/tot; };
const out={all:{n:0}}, A=[];
for(let Y=2018;Y<=2024;Y++){
  const a=mk(Y), b=mk(Y+1), c=cfg({});
  const M0=E.rankAll(a.P,c,a.t,{}), M1=E.rankAll(b.P,c,b.t,{}); const V1={}; M1.rows.forEach(r=>V1[r.k]=r.v);
  const rows=M0.rows.filter(r=>r.v>0).slice(0,250);
  const lastG=r=>{ const l=r.lines&&r.lines[0]; return l?l.g:0; }; const xs=rows.map(r=>({Y, k:r.k, n:r.n, pos:r.pos, age:r.ageNow, v0:r.v, pred:r.v*m1(r), act:V1[r.k]||0, rank:r.rank, prank:r.prank, g:lastG(r), dy:(B.P[r.k]||{}).dy||null, dp:(B.P[r.k]||{}).dp||null, ecr:r.ecr&&r.ecr[0]||null}));
  A.push(...xs);
  const ch_p=xs.map(x=>Math.log((x.pred+5)/(x.v0+5))), ch_a=xs.map(x=>Math.log((x.act+5)/(x.v0+5)));
  const maeNo=xs.reduce((s,x)=>s+Math.abs(x.v0-x.act),0)/xs.length, maeP=xs.reduce((s,x)=>s+Math.abs(x.pred-x.act),0)/xs.length;
  console.log(Y,'->',Y+1,'| change rank corr', sp(ch_p,ch_a).toFixed(3),'| avg miss: no-change',maeNo.toFixed(1),' predicted',maeP.toFixed(1),'| mean pred/actual change',(ch_p.reduce((a,b)=>a+b,0)/xs.length).toFixed(3),(ch_a.reduce((a,b)=>a+b,0)/xs.length).toFixed(3));
}
// by age band, all seasons
const band=x=>x.age<23?'<23':x.age<25?'23-25':x.age<27?'25-27':x.age<29?'27-29':x.age<31?'29-31':'31+';
for(const q of ['QB','RB','WR','TE']) for(const b of ['<23','23-25','25-27','27-29','29-31','31+']){ const xs=A.filter(x=>x.pos===q&&band(x)===b); if(xs.length<15) continue;
  const mp=xs.reduce((s,x)=>s+x.pred/x.v0,0)/xs.length, ma=xs.reduce((s,x)=>s+(x.act)/x.v0,0)/xs.length, med=a=>{ const z=[...a].sort((p,q)=>p-q); return z[Math.floor(z.length/2)]; };
  console.log(q.padEnd(3),b.padEnd(6),'n',String(xs.length).padStart(3),'| predicted median', (100*(med(xs.map(x=>x.pred/x.v0))-1)).toFixed(0).padStart(4)+'%','| actual median',(100*(med(xs.map(x=>x.act/x.v0))-1)).toFixed(0).padStart(4)+'%'); }
const ch_p=A.map(x=>Math.log((x.pred+5)/(x.v0+5))), ch_a=A.map(x=>Math.log((x.act+5)/(x.v0+5)));
fs.writeFileSync('recs_dec.json', JSON.stringify(A)); console.log('ALL change rank corr', sp(ch_p,ch_a).toFixed(3), '| avg miss no-change', (A.reduce((s,x)=>s+Math.abs(x.v0-x.act),0)/A.length).toFixed(1), 'predicted', (A.reduce((s,x)=>s+Math.abs(x.pred-x.act),0)/A.length).toFixed(1));
