// Weekly projection model: expected stat line from recent usage x regressed efficiency -> points in any scoring.
// Exported so the backtest and the page use the same code.
const F=['g','att','py','ptd','pint','car','ry','rtd','tg','rec','recy','rectd','fl','fdP','fdR','fdU','sk'];
const EFF=[ // [stat, per-usage, shrink K in usage units]
  ['py','att',150],['ptd','att',400],['pint','att',400],['fdP','att',300],['sk','att',300],
  ['ry','car',60],['rtd','car',150],['fdU','car',100],
  ['rec','tg',40],['recy','tg',60],['rectd','tg',150],['fdR','tg',80],
  ['fl','touch',300]];
const USE=['att','car','tg'];
function lineOf(a){ const o={}; F.forEach((f,i)=>o[f]=+a[i]||0); o.touch=o.car+o.rec; return o; }
// prior: position means of each efficiency (sum stat / sum usage) from training data
function project(hist, prev, pos, P, M){ // hist: [{w,l}] weeks this season before target (played), prev: last season total line or null
  const {h, m, ks, ru} = P; let wsum=0; const u={att:0,car:0,tg:0};
  const W=hist.length? Math.max(...hist.map(x=>x.w)) : 0;
  hist.forEach(x=>{ const wt=Math.pow(0.5,(W-x.w)/h); wsum+=wt; USE.forEach(k=>u[k]+=wt*x.l[k]); });
  // prior from last season's per-game usage, worth m games
  if(prev && prev.g>0){ USE.forEach(k=>u[k]+=m*prev[k]/prev.g); wsum+=m; }
  if(wsum<=0) return null; USE.forEach(k=>u[k]/=wsum);
  // efficiency: all of this season + last season, shrunk to position means
  const tot={}; [...hist.map(x=>x.l), prev].filter(Boolean).forEach(l=>{ Object.keys(l).forEach(k=>tot[k]=(tot[k]||0)+l[k]); });
  const e={}; EFF.forEach(([s,per,K])=>{ const mu=M[pos][s+'/'+per]||0, n=(tot[per]||0), x=(tot[s]||0); e[s]=(x+K*ks*mu)/(n+K*ks); });
  const L={g:1, att:u.att, car:u.car, tg:u.tg}; EFF.forEach(([s,per])=>{ const base= per==='touch' ? (u.car+u.tg*e.rec) : L[per]; L[s]=base*e[s]; });
  // rushing yards for QBs etc. come from car; nothing else needed
  return L;
}
function means(lines){ // lines: [{pos,l}]
  const M={}; ['QB','RB','WR','TE'].forEach(q=>{ const t={}; lines.filter(x=>x.pos===q).forEach(x=>Object.keys(x.l).forEach(k=>t[k]=(t[k]||0)+x.l[k])); M[q]={}; EFF.forEach(([s,per])=>M[q][s+'/'+per]=(t[per]?t[s]/t[per]:0)); }); return M; }
function pts(L, pos, c){ return L.py/c.pyd + L.ptd*c.ptd + L.pint*c.int + L.ry*0.1 + L.rtd*6 + L.recy*0.1 + L.rectd*6 + L.fl*c.fl + L.rec*(c.ppr + (pos==='TE'?c.tep:0))
  + (c.fd ? (L.fdR+L.fdU)*c.fd : 0) + (c.sack ? L.sk*c.sack : 0) + (L.fdR*(c.fdRec||0) + L.fdU*(c.fdRush||0) + L.fdP*(c.fdPass||0)); }
module.exports={F,lineOf,project,means,pts};
