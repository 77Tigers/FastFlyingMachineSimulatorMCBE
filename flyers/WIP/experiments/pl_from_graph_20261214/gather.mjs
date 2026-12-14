// Per-body and per-arrow facts of every bank flyer -> target/pl_facts.json (about 5 min). Run from the repo root after
// building the site (dist/fastflyer.wasm):  node flyers/WIP/experiments/pl_from_graph_20261214/gather.mjs
// x positions are co-moving: averaged over one cycle with the flyer's own speed taken out.
import {readFileSync,writeFileSync,readdirSync} from 'node:fs';
import {join} from 'node:path';
import {recorder} from '../../../../viewer/graph/cycle.js';
import {identify,movesOf,applyMoves} from '../../../../viewer/graph/blocks.js';
import {parseFlyer} from '../../../../viewer/flyer-io.js';
const engine=(await WebAssembly.instantiate(readFileSync('dist/fastflyer.wasm'),{})).instance.exports;
const copy=(p,n)=>new Uint8Array(engine.memory.buffer,p,n).slice();
const step=(input,tick)=>{
  const p=engine.ff_alloc(input.length);new Uint8Array(engine.memory.buffer,p,input.length).set(input);
  const ok=engine.ff_run(p,input.length,tick,1,0);engine.ff_free(p,input.length);if(!ok)throw Error('engine');
  return {bytes:copy(engine.ff_flyer_ptr(),engine.ff_flyer_len()),shift:[0,1,2].map(i=>Number(engine[`ff_shift_${'xyz'[i]}`]()))};
};
const walk=dir=>readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(join(dir,e.name)):e.name.endsWith('.flyer')?[join(dir,e.name)]:[]);
const WARM=200,T=400,out=[];
for(const file of walk('flyers/bank')){
  const began=performance.now(),start=new Uint8Array(readFileSync(file));
  let bytes=start;const record=recorder(start),flyer=parseFlyer(start),{at,bodyOf,bodies}=identify(flyer);
  const kinds=new Map([...at].map(([pos,id])=>[id,flyer.cells.get(pos)&15]));
  const words=bodies.map(()=>''),peak=bodies.map(()=>null);let origin=[0,0,0],snap=null;
  for(let t=0;t<WARM+T;t++){
    if(t===WARM)snap=new Map([...at].map(([pos,id])=>[id,pos.split(',').map(Number)]));
    const r=step(bytes,t+1);bytes=r.bytes;record.record(bytes,r.shift);
    origin=origin.map((v,i)=>v-r.shift[i]);
    const moves=movesOf(parseFlyer(bytes),origin),hit=new Set();
    for(const {from} of moves){
      const ids=from.map(pos=>at.get(pos)).filter(id=>id!==undefined);
      const bs=new Set(ids.map(id=>bodyOf[id]).filter(b=>b>=0));
      const pistons=ids.filter(id=>kinds.get(id)===9).length,other=ids.filter(id=>bodyOf[id]<0&&kinds.get(id)!==9).length;
      for(const b of bs){hit.add(b);if(t>=WARM&&(!peak[b]||from.length>peak[b][0]))peak[b]=[from.length,pistons,other,bs.size];}
    }
    if(t>=WARM)words.forEach((w,b)=>words[b]+=hit.has(b)?'m':'.');
    applyMoves(at,moves);
  }
  const g=record.graph(),C=g.cycle;
  if(!C){console.log('no cycle',file);continue;}
  const nodes=bodies.map((body,b)=>{
    const cells=body.members.map(id=>snap.get(id)),axis=i=>cells.map(c=>c[i]),u=g.nodes[b].moves/C;
    let moved=0,mean=0;for(let t=0;t<C;t++){mean+=(moved-u*t)/C;if(words[b][t]==='m')moved++;}
    const lo=[0,1,2].map(i=>Math.min(...axis(i))),hi=[0,1,2].map(i=>Math.max(...axis(i)));
    lo[0]+=mean;hi[0]+=mean;
    return {cells:cells.length,lo,hi,columns:new Set(cells.map(c=>c[1]+','+c[2])).size,moves:g.nodes[b].moves,
      load:peak[b]?.[0]??0,pistons:peak[b]?.[1]??0,other:peak[b]?.[2]??0,joint:peak[b]?.[3]??0,word:words[b].slice(0,C)};
  });
  out.push({file:file.replaceAll('\\','/').split('bank/')[1],pl:flyer.pushLimit,cycle:C,pistons:g.pistons,nodes,
    edges:g.edges.filter(e=>e.moves>=.05).map(({src,dst,kind,moves,pistons})=>({src,dst,kind,moves,pistons:pistons.length}))});
  const s=(performance.now()-began)/1000;if(s>8)console.log(file,s.toFixed(1)+' s');
}
writeFileSync('target/pl_facts.json',JSON.stringify(out));console.log(out.length,'flyers');
