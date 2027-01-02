// The constructor: tools/src/construct (Rust), compiled for the browser. Everything that the page knows about the timing and the weight of a
// graph and all that it builds comes from there. The page loads it once for all workers: it gets faster while it runs, and the next
// ones profit from that. tools/constructor.mjs is the same for tools.
import {dotNumber} from './estimate.js?v=__GRAPH_HASH__';

let loading=null;
export const load=()=>loading??=(async()=>{
  const response=await fetch(new URL('../constructor.wasm?v=__CONSTRUCTOR_HASH__',import.meta.url));
  if(!response.ok)throw Error(`could not load the constructor (${response.status})`);
  return WebAssembly.compile(await response.arrayBuffer());
})().catch(error=>{loading=null;throw error;});

const alone={wants:()=>0,show(){},tell(){},next:()=>-1,take(){}}; // for who does not build together with others
/** A constructor of its own, `page`: what it can ask of the page (see browser.rs). `call(name,...)` gives it numbers and lists of bytes,
 * `bytes(at,count)` is a copy of its memory, `output()` what the last call put out. */
export async function instance(module,page=alone){
  const engine=(await WebAssembly.instantiate(module,{page})).exports;
  const bytes=(at,count)=>new Uint8Array(engine.memory.buffer,at,count).slice();
  return {engine,bytes,output:()=>bytes(engine.gc_ptr(),engine.gc_len()),
    call(name,...args){
      const used=[],plain=args.flatMap(arg=>{
        if(typeof arg==='number')return [arg];
        const at=engine.ff_alloc(arg.length);new Uint8Array(engine.memory.buffer,at,arg.length).set(arg);
        used.push([at,arg.length]);return [at,arg.length];
      });
      const good=engine[name](...plain);
      for(const one of used)engine.ff_free(...one);
      return good;
    }};
}

/** The fewest cycles in which every arrow acts a whole number of times: 1, or 2 if there is one that acts every other cycle. */
function wholeAfter(arrows){
  let cycles=1;
  while(arrows.some(({moves})=>Math.abs(moves*cycles-Math.round(moves*cycles))>cycles*1e-6))cycles++;
  return cycles;
}
// The constructor counts in whole numbers.
function graphLines(count,arrows,moves,cycle,dots){
  const over=wholeAfter(arrows);
  return [`graph ${count} ${moves} ${cycle} ${over}`,...arrows.map(({src,dst,kind,moves})=>`arrow ${dst} ${kind} ${src<0?count+dotNumber(src):src} ${Math.round(moves*over)}`),...dots.map(dot=>`dot ${dot.join(' ')}`)];
}
function answer({call,output},name,lines){
  const good=call(name,new TextEncoder().encode(lines.join('\n'))),out=new TextDecoder().decode(output());
  if(!good)throw Error(out);
  return JSON.parse(out);
}

/** The function that says which segments an arrow can go between if all of them make all their moves in a row, the lightest timing from 3 bps on (see rows.rs):
 * {push, pull: per segment those that it can push or pull}, or null if no graph has such a timing. */
export const rowsFinder=constructor=>(count,arrows,moves,cycle,{dots=[]}={})=>answer(constructor,'gc_rows',graphLines(count,arrows,moves,cycle,dots));

/** The function that estimates a graph, every segment of which should move `moves` times in a cycle of `cycle` rt (those that get fewer are
 * unfinished). It returns {pl, expected: what a usual build gets, burden: to choose between graphs, lower is better, strain: per arrow how much it pulls the flyer apart, loads, extra: lengths past 1, stretch: per segment the arrows that make it that long, longer: per segment [arrow, blocks] for how much
 * shorter it could be without that arrow, parts: [{glue, redstone,
 * pistons, power}] per segment, where `power` is for pistons that act elsewhere, open: arrows on loops that do not add up to whole blocks,
 * timing}. `timing` is the one with the lowest push limit: {words: per segment 1 at the ticks where it starts a move, rounds, complete: no other
 * is better, fires: [arrow, tick] for every piston, text: what the constructor builds from, other: null or the text of one with other kinds of pistons that may be lighter, only a build can tell}, or {reason, complete: no timing works at all}.
 * `dots`: per dot the segments with a line to it (see estimate.js). `avoid`: the words of timings that turned out impossible to build. `prefer`: words to try first, such as those of the flyer in view.
 * `steps`: how much work the search for a timing does, if not as usual. `both`: also look for `other`, which takes as long again. */
export function estimator({call,output}){
  const bits=word=>word?[...word].join(''):'-';
  return (count,arrows,moves,cycle,{steps,both,dots=[],avoid=[],prefer=[]}={})=>{
    const lines=[...graphLines(count,arrows,moves,cycle,dots),...steps?[`steps ${steps}`]:[],...both?['both']:[],...avoid.map(words=>`avoid ${words.map(bits).join(' ')}`),`prefer ${prefer.map(bits).join(' ')}`];
    const got=answer({call,output},'gc_estimate',lines);
    got.open=new Set(got.open);
    if(got.timing.words)got.timing.words=got.timing.words.map(word=>Uint8Array.from(word,Number));
    return got;
  };
}
