// The push limit a carry graph should need, and a timing for it: the graph editor's estimate on the command line.
//   node tools/graph_pl.mjs [--cycle RT] "A>B 3" "B<A 1" ...   A pushes B 3 times per cycle, B pulls A once
//   node tools/graph_pl.mjs FLYER.flyer ...                    the graph of a flyer (needs dist/: scripts/build_site.py)
import {readFileSync} from 'node:fs';
import {flyersOf,usualCycle,bringers} from '../viewer/graph/estimate.js';
import {estimate} from './constructor.mjs';

function show(title,names,dots,arrows,moves,cycle,real){
  const {pl,loads,parts,extra,timing,open}=estimate(names.length,arrows,moves,cycle,{dots});
  const state=!timing.reason?timing.complete?'':'   (search stopped: maybe lower)':timing.complete?`   NO TIMING WORKS (${timing.reason})`:`   no timing found (${timing.reason})`;
  console.log(`${title}: PL ${pl===null?'-':Math.round(pl)}${real?` (real ${Math.max(...real)})`:''}, ${(10*moves/cycle).toFixed(2)} bps, cycle ${cycle} rt${state}`);
  for(const i of open)console.log(`  ${bringers(dots,arrows[i].src).map(j=>names[j]).join('|')}${arrows[i].kind==='push'?'>':'<'}${names[arrows[i].dst]} is on a loop that does not close`);
  names.forEach((name,i)=>{
    const {glue,redstone,power,pistons}=parts[i],bridge=loads?loads[i]-glue-redstone-power-pistons:0;
    console.log(`  ${name.padEnd(3)} ${timing.words?[...timing.words[i]].map(v=>v?'m':'.').join(''):''}  load ${loads?Math.round(loads[i]):'-'}`
      +`${real?` (real ${real[i]})`:''} = ${glue+bridge} glue + ${redstone+power} power + ${pistons} pistons, length ${extra?extra[i]+1:'-'}`);
  });
}

const args=process.argv.slice(2),at=args.indexOf('--cycle'),cycle=at<0?null:Number(args.splice(at,2)[1]);
const files=args.filter(arg=>arg.endsWith('.flyer')),text=args.filter(arg=>!arg.endsWith('.flyer'));
if(!args.length)console.log('usage: node tools/graph_pl.mjs [--cycle RT] "A>B 3" "B<A 1" ... | FLYER.flyer ...');
if(text.length){
  const {read}=await import('../viewer/graph/text.js'),{nodes,arrows}=read(JSON.stringify({arrows:text}));
  const names=nodes.map(node=>node.name),list=arrows.map(a=>({...a,src:names.indexOf(a.src),dst:names.indexOf(a.dst)}));
  for(const {nodes:own,dots,arrows:mine,moves} of flyersOf(names.length,list))if(moves)show('graph',own.map(i=>names[i]),dots,mine,moves,cycle??usualCycle(moves));
}
if(files.length){
  const {analyse}=await import('../viewer/graph/cycle.js'),engine=(await WebAssembly.instantiate(readFileSync(new URL('../dist/fastflyer.wasm',import.meta.url)),{})).instance.exports;
  const copy=(p,n)=>new Uint8Array(engine.memory.buffer,p,n).slice();
  const step=(input,tick)=>{
    const p=engine.ff_alloc(input.length);new Uint8Array(engine.memory.buffer,p,input.length).set(input);
    const ok=engine.ff_run(p,input.length,tick,1,0);engine.ff_free(p,input.length);if(!ok)throw Error('the flyer stopped');
    return {bytes:copy(engine.ff_flyer_ptr(),engine.ff_flyer_len()),shift:['x','y','z'].map(axis=>Number(engine[`ff_shift_${axis}`]()))};
  };
  for(const file of files){
    let graph=null;await analyse(new Uint8Array(readFileSync(file)),step,message=>{graph=message.graph??graph;});
    const arrows=graph.edges.map(e=>({...e,moves:Math.abs(e.moves-Math.round(e.moves))<.02?Math.round(e.moves):e.moves}));
    show(file,graph.nodes.map(n=>n.name),graph.dots,arrows,Math.round(graph.nodes[0].moves),graph.cycle,graph.nodes.map(n=>n.load));
  }
}
