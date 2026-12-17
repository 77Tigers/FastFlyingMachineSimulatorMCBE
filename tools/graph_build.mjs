// Builds a flyer from a carry graph: the graph editor's estimate and timing, then graph-construct (Rust) for the blocks.
//   node tools/graph_build.mjs [--cycle RT] [-o OUT.flyer] "A>B 3" "B<A 1" ...
//   node tools/graph_build.mjs --timing "A>B 3" ...    only print what graph-construct gets
//   node tools/graph_build.mjs --free < TIMING    keep the words of a timing only: any segment may make the moves of any other
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {estimate,flyersOf,usualCycle} from '../viewer/graph/estimate.js';
import {timingText,freeText} from '../viewer/graph/plan.js';

export const names=[...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'];
/** The same text for the same graph, however its segments are named. Arrows: [from, '>' or '<', to, moves]. */
export function shape(n,arrows){
  let best=null;
  (function go(order){
    if(order.length<n){for(let i=0;i<n;i++)if(!order.includes(i))go([...order,i]);return;}
    const text=arrows.map(([a,k,b,m])=>`${names[order[a]]}${k}${names[order[b]]} ${m}`).sort().join('|');
    if(best===null||text<best)best=text;
  })([]);
  return best;
}

/** Estimates a graph and builds it. A timing that turns out impossible to build is left out, and the next best one taken.
 * `build` gets the timing as text and returns what it made, with `why` if it made nothing. Returns what estimate() does, how long that took (`ms`), and `built`. */
export async function construct(count,arrows,moves,cycle,build){
  for(const avoid=[];;){
    const began=performance.now(),got=estimate(count,arrows,moves,cycle,{avoid}),ms=performance.now()-began;
    const built=got.timing.words?await build(timingText(got.timing,arrows)):null;
    if(!built?.why||avoid.length===5)return {...got,ms,built};
    avoid.push(got.timing.words);
  }
}

if(process.argv[1]&&process.argv[1]===fileURLToPath(import.meta.url)&&process.argv[2]==='--free'){
  const {readFileSync}=await import('node:fs');
  process.stdout.write(freeText([...readFileSync(0,'utf8').matchAll(/word ([01]+)/g)].map(([,word])=>Uint8Array.from(word,Number))));
}else if(process.argv[1]&&process.argv[1]===fileURLToPath(import.meta.url)){
  const {read}=await import('../viewer/graph/text.js');
  const args=process.argv.slice(2),option=(name,length)=>{const at=args.indexOf(name);return at<0?null:args.splice(at,length)[length-1];};
  const cycle=Number(option('--cycle',2))||null,only=option('--timing',1),out=option('-o',2);
  const {nodes,arrows}=read(JSON.stringify({arrows:args})),named=nodes.map(node=>node.name);
  const [flyer]=flyersOf(named.length,arrows.map(a=>({...a,src:named.indexOf(a.src),dst:named.indexOf(a.dst)})));
  const tool=fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url));
  const build=text=>{const said=execFileSync(tool,['build',...out?['-o',out]:[]],{input:text,encoding:'utf8'});return {said,why:!said.startsWith('built')};};
  const {pl,timing,built}=await construct(flyer.nodes.length,flyer.arrows,flyer.moves,cycle??usualCycle(flyer.moves),only?text=>({said:text}):build);
  if(!built)throw Error(`no timing (${timing.reason})`);
  process.stdout.write(only?built.said:`estimate: PL ${Math.round(pl)}\n${built.said}`);
}
