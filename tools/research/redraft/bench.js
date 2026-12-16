// Bench-weight backtest: 12-team redraft drafts for 2021-25. Eleven rivals draft off FantasyPros' preseason ranks with the
// spread a real league shows (measured from the NarFFL draft); "you" draft off the board's preseason values times roster fit,
// fit = b[pos] + (1-b[pos]) * min(1, lineup gain / value). Score: your best lineup each week 1-17 from real weekly points,
// with any hole filled by a waiver-level player (replacement points per game) so the bench isn't overrated.
const fs=require('fs'), vm=require('vm');
const page=process.argv[2], h=fs.readFileSync(page,'utf8'), js=h.slice(h.lastIndexOf('<script>')+8), eng=js.slice(0, js.indexOf('const {useState, useEffect, useMemo, useRef} = React;'));
const ctx={console,Math,Date,JSON,Object,Array,Number,String,isFinite,Set,Map}; vm.createContext(ctx); vm.runInContext(eng+'\nthis.E={rankAll,DEF,seasonPts,replacement,wkPts,F};', ctx); const E=ctx.E;
const B=JSON.parse(fs.readFileSync('/home/claude/work/bt.json')), EC=JSON.parse(fs.readFileSync('/home/claude/work/rd/rd_ecr.json')), TM=JSON.parse(fs.readFileSync('/home/claude/work/rd/teams.json'));
const YR=365.25*864e5, POS=['QB','RB','WR','TE'], LAST=17, ROUNDS=15, T=12;
const wk1Thu=Y=>{ const d=new Date(Date.UTC(Y,8,1)).getUTCDay(); return Date.UTC(Y,8,1+((8-d)%7)+3,12); };
function lineup(rows, c, val){ const s=rows.slice().sort((a,b)=>val(b)-val(a)), used=new Set(); let tot=0;
  const take=(ok,n)=>{ for(let i=0;i<s.length&&n>0;i++){ const r=s[i]; if(used.has(r)||!ok(r.pos)) continue; used.add(r); n--; tot+=val(r); } };
  take(p=>p==='QB',c.qb); take(p=>p==='RB',c.rb); take(p=>p==='WR',c.wr); take(p=>p==='TE',c.te); take(p=>p!=='QB',c.flex); take(()=>true,c.sf); return {tot,used}; }
const band=e=> e<=24?[0.08,0.53]: e<=60?[-0.02,0.31]: e<=120?[0.02,0.21]:[-0.07,0.13];
const FMT={oneqb:{sf:0,ek:'r1',cap:{QB:2,RB:7,WR:8,TE:2}}, sf:{sf:1,ek:'rsf',cap:{QB:4,RB:7,WR:8,TE:2}}};
// prepare each season x format once: board values, rival ranks, weekly points, waiver level
const SEAS=[];
for(let Y=2021;Y<=2025;Y++) for(const [fk,f] of Object.entries(FMT)){
  const t=wk1Thu(Y)-6*864e5, tm=TM[String(Y)].pre, el=EC[f.ek][Y+'pre']||EC.r1[Y+'pre'], ep={}; el.ids.forEach((k,i)=>ep[k]=i+1);
  const ep1={}; EC.r1[Y+'pre'].ids.forEach((k,i)=>ep1[k]=i+1);
  const P=[]; for(const [pid,p] of Object.entries(B.P)){ if(p.dy&&p.dy>Y) continue; if(!p.bd) continue; const s0=B.S[pid]||{}, s={}; for(const y in s0) if(+y<=Y-1) s[y]=s0[y];
    if(![Y-1,Y-2,Y-3].some(y=>s[y]&&s[y][0]>0) && !(p.dy && p.dy>=Y-1 && p.dp)) continue;
    P.push({k:pid,n:p.n,pos:p.pos,age:(t-Date.parse(p.bd))/YR,ad:t,dp:p.dp||null,dy:p.dy||null,s,wk:{},team:tm[pid]||'FA', ecr: ep1[pid]?[null,null,ep1[pid]]:null}); }
  const c={...E.DEF, teams:12, qb:1, rb:2, wr:3, te:1, flex:1, ppr:1, tep:0, sf:f.sf, league:'redraft'};
  const M=E.rankAll(P,c,t,{}); const v={}; M.rows.forEach(r=>v[r.k]=Math.max(0,r.v));
  const pos={}; P.forEach(p=>pos[p.k]=p.pos);
  const pool=Object.keys(ep).filter(k=>pos[k]&&POS.includes(pos[k])).slice(0,260);
  const wp={}; pool.forEach(k=>{ const o=new Float64Array(LAST+1); Object.entries((B.W[Y]||{})[k]||{}).forEach(([w,a])=>{ w=+w; if(w<1||w>LAST) return; const L={}; E.F.forEach((x,i)=>L[x]=+a[i]||0); o[w]=E.wkPts(L,pos[k],c); }); wp[k]=o; });
  const pts=[]; for(const [pid,s] of Object.entries(B.S)){ const p=B.P[pid]; if(!p) continue; const l=E.seasonPts(s[Y],p.pos,c); if(l&&l.g>=4) pts.push({pos:p.pos,ppg:l.ppg}); }
  const R=E.replacement(pts,c).R;
  SEAS.push({Y,fk,c,cap:f.cap,ep,pool,pos,v,wp,R}); }
const seasonPts=(S,ks)=>{ let tot=0; for(let w=1;w<=LAST;w++){ const rows=ks.map(k=>({pos:S.pos[k], p:S.wp[k][w]}));
  POS.forEach(q=>rows.push({pos:q,p:S.R[q]})); POS.forEach(q=>rows.push({pos:q,p:S.R[q]})); // two waiver-level fill-ins per position
  tot+=lineup(rows,S.c,r=>r.p).tot; } return tot; };
function run(bw, NS, seed0){ const out=[];
  for(const S of SEAS){ if(process.env.ONLY && S.fk!==process.env.ONLY) continue; let seed=seed0; const rnd=()=>{ seed=(seed*16807)%2147483647; return seed/2147483647; }; const g=()=>{ let u=0,w=0; while(!u)u=rnd(); while(!w)w=rnd(); return Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*w); };
    for(let s=0;s<NS;s++){ const me=s%T, d={}; S.pool.forEach(k=>{ const e=S.ep[k],[m,sd]=band(e); d[k]=e*Math.exp(m+sd*g()); });
      const order=[...S.pool].sort((a,b)=>d[a]-d[b]), taken=new Set(), teams=Array.from({length:T},()=>[]), cnt=Array.from({length:T},()=>({QB:0,RB:0,WR:0,TE:0}));
      const byV=[...S.pool].sort((a,b)=>S.v[b]-S.v[a]);
      for(let r=0;r<ROUNDS;r++) for(let i=0;i<T;i++){ const tm=r%2?T-1-i:i; let k=null;
        if(tm===me){ const mine=teams[me].map(x=>({pos:S.pos[x],k:x})), base=lineup(mine,S.c,x=>S.v[x.k]).tot; let best=-1, n=0;
          for(const x of byV){ if(taken.has(x)) continue; if(++n>40) break; const vv=S.v[x]; if(!(vv>0)) continue; const b=bw[S.pos[x]];
            const gain=lineup([...mine,{pos:S.pos[x],k:x}],S.c,y=>S.v[y.k]).tot-base, sc=vv*(b+(1-b)*Math.min(1,Math.max(0,gain)/vv)); if(sc>best){ best=sc; k=x; } }
          if(!k) k=order.find(x=>!taken.has(x)); }
        else k=order.find(x=>!taken.has(x) && cnt[tm][S.pos[x]]<S.cap[S.pos[x]]);
        taken.add(k); teams[tm].push(k); cnt[tm][S.pos[k]]++; }
      const tots=teams.map(ks=>seasonPts(S,ks)); out.push({Y:S.Y,fk:S.fk,pts:tots[me],rank:1+tots.filter((x,i)=>i!==me&&x>tots[me]).length, roster:teams[me]}); } }
  return out; }
module.exports={run,SEAS};
if(require.main===module){ const bw=JSON.parse(process.argv[3]||'{"QB":0.55,"RB":0.55,"WR":0.55,"TE":0.55}'), NS=+(process.argv[4]||60);
  const t0=Date.now(), o=run(bw,NS,777); const avg=f=>(a=>a.reduce((x,y)=>x+y,0)/a.length)(o.filter(f).map(x=>x.pts));
  console.log(JSON.stringify(bw), '1QB', avg(x=>x.fk==='oneqb').toFixed(1), 'SF', avg(x=>x.fk==='sf').toFixed(1), ((Date.now()-t0)/1000).toFixed(1)+'s'); }
