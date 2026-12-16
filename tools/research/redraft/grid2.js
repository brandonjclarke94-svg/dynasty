const {run}=require('./bench.js'); const f=process.argv[3], NS=+process.argv[4];
const score=bw=>{ const a=run(bw,NS,777).filter(x=>x.fk===f); return {pts:a.reduce((s,x)=>s+x.pts,0)/a.length, rank:a.reduce((s,x)=>s+x.rank,0)/a.length}; };
const base={QB:0.4,RB:0.4,WR:0.4,TE:0.4}; console.log(f,'base',JSON.stringify(score(base)));
for(const q of ['QB','RB','WR','TE']) for(const b of [0.1,0.25,0.55,0.7,1]){ const s=score({...base,[q]:b}); console.log(f,q,b,s.pts.toFixed(1),s.rank.toFixed(2)); }
