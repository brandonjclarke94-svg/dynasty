// Yearly accuracy review for the Dynasty Value Board. Read-only: it changes nothing, it reports.
// Usage: node tools/check/yearly_review.js <page.html> <bt.json> [report.md]
// 1. The current rankings on every backtest year (boards from 2020 on, judged on the next two seasons), and on the newest
//    year alone, against expert consensus.
// 2. Each setting the page exposes, nudged up and down. A change is only suggested when it helps BOTH superflex and 1QB by at
//    least 0.003 on all years AND doesn't hurt the newest year: small gains that don't hold up are noise.
// 3. The Buy/Sell call hit rates, re-measured (ties scored fairly) and set against the rates the page shows.
const fs = require('fs'), path = require('path');
const [page, bt, outFile] = process.argv.slice(2);
if(!page || !bt) { console.log('usage: node yearly_review.js <page.html> <bt.json> [report.md]'); process.exit(1); }
const comps = path.join(__dirname, '..', '..', 'comps.json'), t0 = Date.now();
const B = JSON.parse(fs.readFileSync(bt)), LAST = Math.max(...Object.values(B.S).flatMap(s=>Object.keys(s).map(Number))), NEW = LAST - 2;
const load = (first) => { if(first) process.env.DVB_BT_FIRST = String(first); else delete process.env.DVB_BT_FIRST;
  delete require.cache[require.resolve('./bt_cur.js')]; return require('./bt_cur.js')(page, bt, comps); };
const runAll = load(null), runNew = load(NEW);
const L = []; const say = s => { L.push(s); console.log(s); };
const f3 = x => x==null ? '–' : x.toFixed(3);

say(`# Dynasty Value Board: yearly accuracy review (${new Date().toISOString().slice(0,10)})`);
say(`Backtest data through the ${LAST} season. Boards from 2020 to ${NEW} (end of season, plus week 8 from 2021), each judged on what players scored above replacement over the next two seasons. Spearman rank correlation: 1.0 = perfect order.\n`);
const base = runAll({}), baseN = runNew({});
say('## 1. Current rankings');
say('| | Superflex | 1QB |'); say('|---|---|---|');
say(`| Board, all years | ${f3(base.sf.all)} | ${f3(base.oneqb.all)} |`);
say(`| Board on the expert-ranked set | ${f3(base.sf['board on expert set'])} | ${f3(base.oneqb['board on expert set'])} |`);
say(`| Experts on the same set | ${f3(base.sf['experts all'])} | ${f3(base.oneqb['experts all'])} |`);
say(`| Board, newest year only (${NEW}) | ${f3(baseN.sf.all)} | ${f3(baseN.oneqb.all)} |`);
say(`| Experts, newest year only | ${f3(baseN.sf['experts all'])} | ${f3(baseN.oneqb['experts all'])} |`);
say(`\nBy position (superflex, all years): QB ${f3(base.sf.QB)}, RB ${f3(base.sf.RB)}, WR ${f3(base.sf.WR)}, TE ${f3(base.sf.TE)}.\n`);

say('## 2. Settings, nudged');
const KNOBS = {ecrw:[0.35, 0.65, 0.8], mktw:[0.5, 1.0], upside:[0.75, 1.25], dcw:[0.75, 1.25], star:[1.05, 1.25], athw:[0.5, 1.5]};
say('| Setting (now) | Tried | Superflex | 1QB | Newest yr SF | Newest yr 1QB | Verdict |'); say('|---|---|---|---|---|---|---|');
const DEF = runAll.E ? runAll.E.DEF : null, sug = [];
for(const [k, vals] of Object.entries(KNOBS)){
  for(const v of vals){ const r = runAll({[k]:v}), rn = runNew({[k]:v});
    const dS = r.sf.all - base.sf.all, dQ = r.oneqb.all - base.oneqb.all, nS = rn.sf.all - baseN.sf.all, nQ = rn.oneqb.all - baseN.oneqb.all;
    const ok = dS >= 0.003 && dQ >= 0.003 && nS >= -0.001 && nQ >= -0.001; if(ok) sug.push({k, v, dS, dQ});
    const sg = x => (x>=0?'+':'')+x.toFixed(3);
    say(`| ${k} | ${v} | ${sg(dS)} | ${sg(dQ)} | ${sg(nS)} | ${sg(nQ)} | ${ok ? '**worth a look**' : 'keep'} |`); } }
say(sug.length ? `\nSuggested for the owner to consider (not applied): ${sug.sort((a,b)=>(b.dS+b.dQ)-(a.dS+a.dQ)).map(s=>`${s.k} = ${s.v} (+${s.dS.toFixed(3)} superflex, +${s.dQ.toFixed(3)} 1QB)`).join('; ')}.` : '\nNo setting change clears the bar: keep the current settings.');

say('\n## 3. Buy / Sell call hit rates, re-measured');
delete process.env.DVB_BT_FIRST; const G = require('./bt_gap.js')(page, bt, comps)({});
const LIM = {QB:30, RB:50, WR:60, TE:24}, rows = [...G.sf, ...G.oneqb].filter(x=>Math.min(x.b,x.e) <= LIM[x.pos]);
const rate = (a, d) => a.length ? `${Math.round(100*a.filter(x=>d==='buy' ? x.a < x.e : x.a > x.e).length/a.length)}% (${a.length})` : '–';
const buyGap = rows.filter(x=>x.e/x.b >= 1.3 && x.e-x.b >= 6), sellGap = rows.filter(x=>x.b/x.e >= 1.15 && x.b-x.e >= 3);
const ag = [['under 23', x=>x.age<23], ['23-25', x=>x.age>=23&&x.age<25.5], ['25.5-28', x=>x.age>=25.5&&x.age<28], ['28+', x=>x.age>=28]];
const nb = buyGap.filter(x=>Math.min(x.b,x.e) > 12);
say('Shown on the page now: Buy only for RB/WR 28+ outside the top 12 (78%); Sell under 23 76-80%, 23-25 59-69%, 25.5-28 71%, 28+ 54%, TE 57%.\n');
say('| Group | Board higher (buy) right | Board lower (sell) right |'); say('|---|---|---|');
say(`| All | ${rate(buyGap,'buy')} | ${rate(sellGap,'sell')} |`);
say(`| Either side top 12 | ${rate(buyGap.filter(x=>Math.min(x.b,x.e)<=12),'buy')} | – |`);
for(const [l, f] of ag) say(`| ${l} | ${rate(nb.filter(f),'buy')} | ${rate(sellGap.filter(f),'sell')} |`);
say(`| RB/WR 28+ (the one Buy group) | ${rate(nb.filter(x=>x.age>=28 && (x.pos==='RB'||x.pos==='WR')),'buy')} | – |`);
say(`| QB/TE 28+ | ${rate(nb.filter(x=>x.age>=28 && (x.pos==='QB'||x.pos==='TE')),'buy')} | – |`);
say(`| Tight ends | – | ${rate(sellGap.filter(x=>x.pos==='TE'),'sell')} |`);
say(`| Newest year only (${NEW}) | ${rate(nb.filter(x=>x.Y===NEW && x.age>=28 && (x.pos==='RB'||x.pos==='WR')),'buy')} vet RB/WR | ${rate(sellGap.filter(x=>x.Y===NEW),'sell')} |`);
say('\nIf a group the page calls (vet RB/WR buys, any sell group) has fallen well below its shown rate, or a group without a call has risen clearly above 60% with 100+ cases, the call rules are worth revisiting.');
say(`\n(${((Date.now()-t0)/1000).toFixed(0)}s)`);
if(outFile) fs.writeFileSync(outFile, L.join('\n') + '\n');
