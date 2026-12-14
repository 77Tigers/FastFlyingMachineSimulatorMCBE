// Per-piston, per-tick facts of every bank flyer -> target/pl_ticks.json. Run from the repo root after building the site:
//   node flyers/WIP/experiments/pl_from_graph_20261214/gather_ticks.mjs
// Window: the last max(3 cycles, 40 ticks) after a warm-up of 200. Ticks are relative to the start of the window.
// bodies: cells [x,y,z] at window start, starts (ticks a move starts). pistons: pos, sticky, dir, acts {ext, act, push/pull,
// hit bodies, load, sources at the extension}, rides [tick, bodies]. other: power and plain blocks: kind, pos, rides.
import {readFileSync,writeFileSync,readdirSync} from 'node:fs';
import {join} from 'node:path';
import {identify,movesOf,applyMoves,key} from '../../../../viewer/graph/blocks.js';
import {parseFlyer} from '../../../../viewer/flyer-io.js';
const engine=(await WebAssembly.instantiate(readFileSync('dist/fastflyer.wasm'),{})).instance.exports;
const copy=(p,n)=>new Uint8Array(engine.memory.buffer,p,n).slice();
const step=(input,tick)=>{
  const p=engine.ff_alloc(input.length);new Uint8Array(engine.memory.buffer,p,input.length).set(input);
  const ok=engine.ff_run(p,input.length,tick,1,0);engine.ff_free(p,input.length);if(!ok)throw Error('engine');
  return {bytes:copy(engine.ff_flyer_ptr(),engine.ff_flyer_len()),shift:[0,1,2].map(i=>Number(engine[`ff_shift_${'xyz'[i]}`]()))};
};
const walk=dir=>readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(join(dir,e.name)):e.name.endsWith('.flyer')?[join(dir,e.name)]:[]);
const D=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
const xyz=id=>id.split(',').map(Number),plus=(p,d,k=1)=>p.map((v,i)=>v+k*d[i]);
const facts=new Map(JSON.parse(readFileSync('target/pl_facts.json')).map(f=>[f.file,f]));
const WARM=200,out=[];
for(const file of walk('flyers/bank')){
  const name=file.replaceAll('\\','/').split('bank/')[1],cycle=facts.get(name)?.cycle;if(!cycle)continue;
  let bytes=new Uint8Array(readFileSync(file)),origin=[0,0,0];
  const flyer=parseFlyer(bytes),{at,bodyOf,bodies}=identify(flyer),cell0=new Map([...at].map(([pos,id])=>[id,flyer.cells.get(pos)]));
  const T=Math.max(40,3*cycle),starts=bodies.map(()=>[]),rides=new Map(),acts=new Map(),ext=new Map();let snap=null;
  for(let t=-WARM;t<T;t++){
    if(t===0)snap=new Map([...at].map(([pos,id])=>[id,xyz(pos)]));
    const before=t>=0?parseFlyer(bytes):null,o0=origin;
    const r=step(bytes,t+WARM+1);bytes=r.bytes;origin=origin.map((v,i)=>v-r.shift[i]);
    const now=parseFlyer(bytes),moves=movesOf(now,origin);
    if(t>=0){
      const abs=cells=>new Map([...cells].map(([pos,c])=>[key(plus(xyz(pos),o0)),c])),B=abs(before.cells);
      for(const [pos,cell] of now.cells){ // pistons that started to extend this tick, and what powered them
        if((cell&15)!==9||((cell>>10)&3)!==1)continue;
        const P=plus(xyz(pos),origin),id=at.get(key(P));if(id===undefined)continue;
        const front=(cell>>5)&7,src=[];
        D.forEach((d,i)=>{
          if(i===front)return;
          const q=plus(P,d),c=B.get(key(q));if(c===undefined||c&16)return;
          const kind=c&15,aims=(b,e)=>D[(b>>5)&7].every((v,n)=>v===-e[n]);
          if(kind===6||kind===8||(kind===7&&c&256&&aims(c,d)))src.push({kind,id:at.get(key(q)),side:i});
          if(kind===1||kind===2||kind===3||kind===5)for(const e of D){ // strongly powered through a solid block
            const s=plus(q,e),b=B.get(key(s));
            if(b!==undefined&&!(b&16)&&((b&15)===8||((b&15)===7&&b&256))&&aims(b,e))src.push({kind:b&15,id:at.get(key(s)),side:i,via:at.get(key(q))});
          }
        });
        ext.set(id,[t,src]);
      }
      for(const {piston,pull,from} of moves){
        const ids=from.map(pos=>at.get(pos)).filter(id=>id!==undefined),hit=[...new Set(ids.map(id=>bodyOf[id]).filter(b=>b>=0))];
        for(const b of hit)if(starts[b].at(-1)!==t)starts[b].push(t);
        for(const id of ids)if(bodyOf[id]<0)(rides.get(id)??rides.set(id,[]).get(id)).push([t,hit]);
        const id=at.get(piston),[e,src]=ext.get(id)??[null,[]];
        (acts.get(id)??acts.set(id,[]).get(id)).push({ext:e,act:t,pull,hit,load:from.length,src});
      }
    }
    applyMoves(at,moves);
  }
  const pistons=[],other=[];
  for(const [id,c] of cell0){
    if(bodyOf[id]>=0)continue;
    const base={id,kind:c&15,cell:c,pos:snap.get(id),rides:rides.get(id)??[]};
    if((c&15)===9)pistons.push({...base,sticky:!!(c&256),dir:(c>>5)&7,acts:acts.get(id)??[]});else other.push(base);
  }
  out.push({file:name,cycle,T,bodies:bodies.map((b,i)=>({name:b.name,cells:b.members.map(id=>snap.get(id)),glue:b.material,starts:starts[i]})),pistons,other});
}
writeFileSync('target/pl_ticks.json',JSON.stringify(out));console.log(out.length,'flyers');
