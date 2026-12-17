// Scores change_study.mjs: per suggester (and random), how often a change builds lighter than the flyer and than the flyer built again,
// and how well the change of the estimate tells that. node flyers/WIP/experiments/one_page_20261217/change_score.mjs [target/change_study.jsonl]
import {readFileSync} from 'node:fs';
const rows=readFileSync(process.argv[2]??'target/change_study.jsonl','utf8').trim().split('\n').map(JSON.parse).filter(r=>r.built);
const R=Math.round,pl=list=>Math.max(...list.map(R));
for(const r of rows){r.without=Math.min(pl(r.real),r.same?pl(r.same):Infinity);r.gain=r.without-pl(r.built);r.drop=pl(r.before)-pl(r.after);}
const graphs=new Set(rows.map(r=>r.graph));
console.log(`${rows.length} built changes of ${graphs.size} graphs`);
const tags=[...new Set(rows.flatMap(r=>r.tags))].sort();
const line=(name,list)=>{
  if(!list.length)return;
  const lighter=list.filter(r=>r.gain>0).length,graphsHelped=new Set(list.filter(r=>r.gain>0).map(r=>r.graph)).size;
  console.log(`${name.padEnd(20)} ${String(list.length).padStart(5)} changes, lighter ${(100*lighter/list.length).toFixed(1).padStart(5)}% (${graphsHelped} graphs), mean ${(list.reduce((s,r)=>s+(pl(r.built)-r.without),0)/list.length).toFixed(2).padStart(6)}`);
};
for(const tag of tags)line(tag,rows.filter(r=>r.tags.includes(tag)));
line('any suggester',rows.filter(r=>r.tags.some(t=>t!=='random')));
line('random only',rows.filter(r=>r.tags.length===1&&r.tags[0]==='random'));
console.log('\nby the change of the estimate:');
for(const d of [...new Set(rows.map(r=>Math.max(-3,Math.min(3,r.drop))))].sort((a,b)=>a-b))line(`estimate ${d>0?'-':'+'}${Math.abs(d)}${Math.abs(d)===3?' or more':''}`,rows.filter(r=>Math.max(-3,Math.min(3,r.drop))===d));
console.log('\ngraphs: flyer PL minus the flyer built again:',Object.entries([...graphs].map(g=>rows.find(r=>r.graph===g)).reduce((m,r)=>{const k=r.same?pl(r.real)-pl(r.same):'none';m[k]=(m[k]||0)+1;return m;},{})).map(([k,v])=>`${k}:${v}`).join(' '));
