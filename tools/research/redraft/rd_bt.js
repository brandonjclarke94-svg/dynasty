// Redraft backtest: the page's own redraft board at late August (and week 8) of 2021-2025, judged on points above
// replacement over the rest of that season; experts' redraft ranks blended within each position at weight w.
const fs=require('fs'), vm=require('vm');
const page=process.argv[2], h=fs.readFileSync(page,'utf8'), js=h.slice(h.lastIndexOf('<script>')+8), eng=js.slice(0, js.indexOf('const {useState, useEffect, useMemo, useRef} = React;'));
const ctx={console,Math,Date,JSON,Object,Array,Number,String,isFinite,Set,Map}; vm.createContext(ctx); vm.runInContext(eng+'\nthis.E={rankAll,DEF,seasonPts,replacement};', ctx); const E=ctx.E;
const B=JSON.parse(fs.readFileSync('/home/claude/work/bt.json')), EC=JSON.parse(fs.readFileSync('rd_ecr.json')), TM=JSON.parse(fs.readFileSync('teams.json'));
const YR=365.25*864e5, POS=['QB','RB','WR','TE'];
const wk1Thu=Y=>{ const d=new Date(Date.UTC(Y,8,1)).getUTCDay(); return Date.UTC(Y,8,1+((8-d)%7)+3,12); }, weekEnd=(Y,w)=>wk1Thu(Y)+(5+7*(w-1))*864e5;
const cum=(wk,from,to)=>{ let a=null; for(const [x,l] of Object.entries(wk||{})){ const w=+x; if(w>=from&&w<=to) a=a?a.map((v,i)=>v+(+l[i]||0)):l.map(v=>+v||0); } return a; };
const Rc={}; const seasonR=(y,c,key)=>{ const k=key+y; if(Rc[k]) return Rc[k]; const pts=[]; for(const [pid,s] of Object.entries(B.S)){ const p=B.P[pid]; if(!p) continue; const l=E.seasonPts(s[y],p.pos,c); if(l&&l.g>=4) pts.push({pos:p.pos,ppg:l.ppg}); } return Rc[k]=E.replacement(pts,c).R; };
const vorp=(line,pos,y,c,key)=>{ const l=E.seasonPts(line,pos,c); if(!l) return 0; return Math.max(0, l.pts-seasonR(y,c,key)[pos]*l.g); };
const rk=a=>{ const idx=a.map((v,i)=>[v,i]).sort((x,y)=>x[0]-y[0]), r=new Array(a.length); let i=0; while(i<idx.length){ let j=i; while(j+1<idx.length&&idx[j+1][0]===idx[i][0]) j++; for(let k=i;k<=j;k++) r[idx[k][1]]=(i+j)/2; i=j+1; } return r; };
const pear=(x,y)=>{ const n=x.length, mx=x.reduce((a,b)=>a+b,0)/n, my=y.reduce((a,b)=>a+b,0)/n; let a=0,b=0,d=0; for(let i=0;i<n;i++){ a+=(x[i]-mx)*(y[i]-my); b+=(x[i]-mx)**2; d+=(y[i]-my)**2; } return a/Math.sqrt(b*d); };
const sp=(x,y)=>pear(rk(x),rk(y));
const FMT={oneqb:{sf:0,qb:1,ek:'r1'}, sf:{sf:1,qb:1,ek:'rsf'}};
const cps=[];
for(let Y=2021;Y<=2025;Y++) for(const mid of [0,1]){
  const t = mid ? weekEnd(Y,8) : wk1Thu(Y)-6*864e5, P=[];
  const tm = TM[String(Y)][mid?'w8':'pre'];
  for(const [pid,p] of Object.entries(B.P)){ if(p.dy && p.dy>Y) continue; if(!p.bd) continue; const s0=B.S[pid]||{}, s={};
    for(const y in s0) if(+y<=Y-1) s[y]=s0[y];
    let wk={}; if(mid){ const a=cum((B.W[Y]||{})[pid],1,8); if(a) s[Y]=a; Object.entries((B.W[Y]||{})[pid]||{}).forEach(([w,l])=>{ if(+w<=8) wk[w]=l; }); }
    if(![Y,Y-1,Y-2].some(y=>s[y]&&s[y][0]>0) && !(p.dy && p.dy>=Y-1 && p.dp)) continue;
    P.push({k:pid, n:p.n, pos:p.pos, age:(t-Date.parse(p.bd))/YR, ad:t, dp:p.dp||null, dy:p.dy||null, s, wk, team:tm[pid]||'FA', _s0:s0, _w:(B.W[Y]||{})[pid]}); }
  const el=EC['r1'][Y+(mid?'w8':'pre')]; if(el && process.env.ENGINE){ const pos={}; el.ids.forEach((k,i)=>pos[k]=i+1); P.forEach(p=>{ if(pos[p.k]) p.ecr=[null,null,pos[p.k]]; }); }
  cps.push({Y, mid, t, P}); }
const blend=(rows, order, w)=>{ // within each position: experts' positional order blended with the board's (log ranks), hand out the board's ladder
  if(!w) return rows.map(r=>r.v); const eAll={}; order.forEach((k,i)=>eAll[k]=i); const out=new Map();
  for(const q of POS){ const Q=rows.filter(r=>r.pos===q && r.v>0); const lad=Q.map(r=>r.v).sort((a,b)=>b-a); const bR=new Map([...Q].sort((a,b)=>b.v-a.v).map((r,i)=>[r,i+1]));
    const listed=Q.filter(r=>eAll[r.k]!=null).sort((a,b)=>eAll[a.k]-eAll[b.k]); const eR=new Map(listed.map((r,i)=>[r,i+1])); Q.forEach(r=>{ if(!eR.has(r)) eR.set(r, Math.max(listed.length+1, bR.get(r))); });
    [...Q].sort((a,b)=>((1-w)*Math.log(bR.get(a))+w*Math.log(eR.get(a)))-((1-w)*Math.log(bR.get(b))+w*Math.log(eR.get(b)))).forEach((r,i)=>out.set(r, lad[i])); }
  return rows.map(r=>out.has(r)?out.get(r):r.v); };
const blendAll=(rows, order, w)=>{ // across all positions: experts' overall order blended with the board's, hand out the board's overall ladder
  const eAll={}; order.forEach((k,i)=>eAll[k]=i); const Q=rows.filter(r=>r.v>0), lad=Q.map(r=>r.v).sort((a,b)=>b-a), bR=new Map([...Q].sort((a,b)=>b.v-a.v).map((r,i)=>[r,i+1]));
  const listed=Q.filter(r=>eAll[r.k]!=null).sort((a,b)=>eAll[a.k]-eAll[b.k]); const eR=new Map(listed.map((r,i)=>[r,i+1])); Q.forEach(r=>{ if(!eR.has(r)) eR.set(r, Math.max(listed.length+1, bR.get(r))); });
  const out=new Map(); [...Q].sort((a,b)=>((1-w)*Math.log(bR.get(a))+w*Math.log(eR.get(a)))-((1-w)*Math.log(bR.get(b))+w*Math.log(eR.get(b)))).forEach((r,i)=>out.set(r, lad[i])); return rows.map(r=>out.has(r)?out.get(r):r.v); };
const MODE=process.env.MODE||'pos';
const W=(process.argv[3]||'0,0.25,0.5,0.65,0.75,0.85,1').split(',').map(Number), over=JSON.parse(process.argv[4]||'{}');
const res={};
for(const [fk,f] of Object.entries(FMT)) for(const cp of cps){
  const c={...E.DEF, teams:12, qb:1, rb:2, wr:3, te:1, flex:1, ppr:1, tep:0, sf:f.sf, league:'redraft', ...over};
  const M=E.rankAll(cp.P, c, cp.t, {}); const by={}; cp.P.forEach(p=>by[p.k]=p);
  const ek = cp.mid ? 'r1' : f.ek, el=EC[ek][cp.Y+(cp.mid?'w8':'pre')]; const order=el?el.ids:[];
  const rows=M.rows.filter(r=>by[r.k]);
  const tgt=r=>{ const p=by[r.k]; if(cp.mid){ const rest=cum(p._w,9,99); return rest?vorp(rest,p.pos,cp.Y,c,fk):0; } return vorp(p._s0[cp.Y],p.pos,cp.Y,c,fk); };
  const T=new Map(rows.map(r=>[r,tgt(r)])); const ePos={}; order.forEach((k,i)=>ePos[k]=i+1);
  const N=200, pool=new Set([...[...rows].sort((a,b)=>b.v-a.v).slice(0,N), ...[...rows].sort((a,b)=>T.get(b)-T.get(a)).slice(0,N), ...rows.filter(r=>ePos[r.k]&&ePos[r.k]<=N)]); const Pl=[...pool];
  for(const w of W){ const vv=(MODE==='all'?blendAll:blend)(rows, order, w), V=new Map(rows.map((r,i)=>[r,vv[i]]));
    const key=`${fk} ${cp.mid?'week8':'preseason'} w=${w}`; const acc=res[key]=res[key]||{all:[],QB:[],RB:[],WR:[],TE:[]};
    acc.all.push(sp(Pl.map(r=>V.get(r)), Pl.map(r=>T.get(r))));
    for(const q of POS){ const Q=Pl.filter(r=>r.pos===q); acc[q].push(sp(Q.map(r=>V.get(r)), Q.map(r=>T.get(r)))); } }
  // experts alone (their own overall order) for reference
  const key=`${fk} ${cp.mid?'week8':'preseason'} experts-own-order`; const acc=res[key]=res[key]||{all:[]}; const Pe=Pl.filter(r=>ePos[r.k]); acc.all.push(sp(Pe.map(r=>-ePos[r.k]), Pe.map(r=>T.get(r))));
}
const avg=a=>+(a.reduce((x,y)=>x+y,0)/a.length).toFixed(3);
for(const [k,v] of Object.entries(res)) console.log(k.padEnd(34), Object.entries(v).map(([q,a])=>q+' '+avg(a)+(q==='all'?' ['+a.map(x=>x.toFixed(2)).join(' ')+']':'')).join(' | '));
