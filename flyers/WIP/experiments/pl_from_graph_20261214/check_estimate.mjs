// New estimate (viewer/graph/estimate.js) against every real flyer.  node .../check_estimate.mjs [-v]
import {readFileSync} from 'node:fs';
import {estimate} from '../../../../viewer/graph/estimate.js';
const verbose=process.argv.includes('-v'),rows=[];
for(const f of JSON.parse(readFileSync('target/pl_facts.json'))){
  const m=f.nodes[0].moves;if(f.nodes.some(q=>Math.abs(q.moves-m)>1e-6))continue;
  const E=f.edges.filter(e=>e.src!==e.dst).map(e=>({...e,moves:Math.abs(e.moves-Math.round(e.moves))<.02?Math.round(e.moves):e.moves}));
  const t=performance.now(),r=estimate(f.nodes.length,E,m,f.cycle,1000);
  rows.push({f,m,r,ms:performance.now()-t,real:Math.max(...f.nodes.map(q=>q.load))});
}
// The best flyer of every graph is what an estimate can be judged by.
const best=new Map();
for(const x of rows){const k=[x.m,x.f.cycle,x.f.nodes.length,x.r.pl,x.f.edges.map(e=>e.kind+Math.round(e.moves)).sort().join()].join('|');if(!best.has(k)||best.get(k).real>x.real)best.set(k,x);}
const list=[...best.values()].sort((a,b)=>a.real-b.real),miss=[];
for(const {f,m,r,ms,real} of verbose?rows:list){
  if(r.pl!==null)miss.push(real-r.pl);
  console.log(f.file.slice(0,44).padEnd(45),`${(10*m/f.cycle).toFixed(2)} bps N${f.nodes.length}`.padEnd(13),`real ${real}  estimate ${r.pl}`.padEnd(24),r.timing.reason??'',ms>50?ms.toFixed(0)+' ms':'');
}
miss.sort((a,b)=>a-b);console.log('real - estimate:',Object.entries(miss.reduce((c,v)=>(c[v]=(c[v]||0)+1,c),{})).sort((a,b)=>a[0]-b[0]).map(([k,v])=>`${k}: ${v}`).join('  '),' median',miss[miss.length>>1]);
