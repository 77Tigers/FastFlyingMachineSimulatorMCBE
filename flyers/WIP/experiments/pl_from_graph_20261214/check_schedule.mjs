// Does the scheduler find a working timing for the graph of every real flyer?  node .../check_schedule.mjs [budget ms] [-v]
import {readFileSync} from 'node:fs';
import {schedule} from '../../../../viewer/graph/timing.js';
const F=JSON.parse(readFileSync('target/pl_facts.json')),budget=Number(process.argv[2])||1000,verbose=process.argv.includes('-v');
const tally={};
for(const f of F){
  const n=f.nodes.length,m=f.nodes[0].moves;let edges=f.edges.filter(e=>e.src!==e.dst);
  // Averages of a few cycles can be a little off whole numbers.
  edges=edges.map(e=>({...e,moves:Math.abs(e.moves-Math.round(e.moves))<.02?Math.round(e.moves):e.moves}));
  const t0=performance.now();let r=schedule(n,edges,m,f.cycle,{budget});
  if(r.reason==='timing'||r.reason==='power'){const s=schedule(n,edges,m,f.cycle,{budget,more:true});if(!s.reason)r={...s,more:true};}
  const ms=performance.now()-t0;
  const what=r.reason?(r.complete?'IMPOSSIBLE ':'gave up ')+r.reason:r.more?'ok (two cells)':'ok';(tally[what]??=[]).push(ms);
  if(what!=='ok'||verbose)console.log(f.file.padEnd(46),`N${n} C${f.cycle} m${m}`,what,ms.toFixed(0)+' ms');
}
for(const k in tally)console.log(k,tally[k].length,'median',tally[k].sort((a,b)=>a-b)[tally[k].length>>1].toFixed(1)+' ms');
