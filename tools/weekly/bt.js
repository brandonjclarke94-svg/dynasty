const fs=require('fs'); const Mo=require('./model.js'); const B=JSON.parse(fs.readFileSync('../bt/bt.json'));
const c={pyd:25,ptd:4,int:-2,fl:-2,ppr:1,tep:0};
const Y0=+process.argv[2]||2018, Y1=+process.argv[3]||2025;
// precompute per player season weekly lines
const PW={}; for(const [Y,W] of Object.entries(B.W)) for(const [pid,wk] of Object.entries(W)){ const p=B.P[pid]; if(!p||!['QB','RB','WR','TE'].includes(p.pos)) continue; (PW[pid]=PW[pid]||{})[Y]=Object.entries(wk).map(([w,a])=>({w:+w,l:Mo.lineOf(a)})).filter(x=>x.l.g>0).sort((a,b)=>a.w-b.w); }
const seasonTot=(pid,Y)=>{ const a=(PW[pid]||{})[Y]; if(!a||!a.length) return null; const t={}; a.forEach(x=>Object.keys(x.l).forEach(k=>t[k]=(t[k]||0)+x.l[k])); return t; };
const MCache={}; const meansUpTo=Y=>MCache[Y]||(MCache[Y]=Mo.means(Object.entries(PW).flatMap(([pid,s])=>Object.entries(s).filter(([y])=>+y<Y&&+y>=Y-3).flatMap(([y,a])=>a.map(x=>({pos:B.P[pid].pos,l:x.l}))))));
function run(P, label){ const pr=[], ac=[], base=[];
  for(let Y=Y0;Y<=Y1;Y++){ const M=meansUpTo(Y);
    for(const [pid,s] of Object.entries(PW)){ const a=s[Y]; if(!a) continue; const pos=B.P[pid].pos, prev=seasonTot(pid,Y-1);
      for(const t of a){ if(t.w<4||t.w>17) continue; const hist=a.filter(x=>x.w<t.w); if(hist.length<2) continue;
        const L=Mo.project(hist,prev,pos,P,M); if(!L) continue; const p=Mo.pts(L,pos,c), act=Mo.pts(t.l,pos,c);
        const bp=hist.reduce((s,x)=>s+Mo.pts(x.l,pos,c),0)/hist.length;
        if(Math.max(p,bp)<5) continue; pr.push(p); ac.push(act); base.push(bp); } } }
  const corr=(x,y)=>{const n=x.length,mx=x.reduce((a,b)=>a+b)/n,my=y.reduce((a,b)=>a+b)/n;let s=0,a=0,b=0;for(let i=0;i<n;i++){s+=(x[i]-mx)*(y[i]-my);a+=(x[i]-mx)**2;b+=(y[i]-my)**2;}return s/Math.sqrt(a*b);};
  const mae=(x,y)=>x.reduce((s,v,i)=>s+Math.abs(v-y[i]),0)/x.length;
  console.log(label.padEnd(28),'n',pr.length,'model corr',corr(pr,ac).toFixed(4),'MAE',mae(pr,ac).toFixed(3),'| season-avg corr',corr(base,ac).toFixed(4),'MAE',mae(base,ac).toFixed(3));
}
module.exports={run};
if(require.main===module){ for(const h of [2,4,8]) for(const m of [2,4]) for(const ks of [0.5,1,2]) run({h,m,ks},`h${h} m${m} ks${ks}`); }
