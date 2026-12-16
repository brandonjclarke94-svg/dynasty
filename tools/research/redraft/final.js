const {run}=require('./bench.js'); const NS=+process.argv[3];
const sets={now:{QB:0.55,RB:0.55,WR:0.55,TE:0.55}, A:{QB:0.1,RB:0.25,WR:1,TE:0.4}, B:{QB:0.25,RB:0.4,WR:0.85,TE:0.4}, C:{QB:0.25,RB:0.25,WR:0.85,TE:0.55}};
for(const [n,bw] of Object.entries(sets)){ const o=run(bw,NS,4242); const line=[n];
  for(const f of [process.env.ONLY]){ const a=o.filter(x=>x.fk===f); line.push(f, (a.reduce((s,x)=>s+x.pts,0)/a.length).toFixed(1), 'rk', (a.reduce((s,x)=>s+x.rank,0)/a.length).toFixed(2), 'top3', (100*a.filter(x=>x.rank<=3).length/a.length).toFixed(1)+'%',
    'by yr', [2021,2022,2023,2024,2025].map(y=>{ const b=a.filter(x=>x.Y===y); return (b.reduce((s,x)=>s+x.pts,0)/b.length).toFixed(0); }).join(' ')); }
  console.log(line.join(' ')); }
