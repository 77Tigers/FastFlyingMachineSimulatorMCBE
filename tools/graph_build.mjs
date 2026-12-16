// Builds a flyer from a carry graph: the graph editor's estimate and timing, then graph-construct (Rust) for the blocks.
//   node tools/graph_build.mjs [--cycle RT] [-o OUT.flyer] "A>B 3" "B<A 1" ...
//   node tools/graph_build.mjs --timing "A>B 3" ...    only print what graph-construct gets
//   node tools/graph_build.mjs --free < TIMING    keep the words of a timing only: any segment may make the moves of any other
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {estimate,flyersOf,usualCycle} from '../viewer/graph/estimate.js';
import {ways,counts} from '../viewer/graph/timing.js';

/** The timing as text: the word of every segment, then every move with the piston that makes it, and all ways that
 * piston can spend the cycle (tick by tick: the segment that carries it, 0 1 2 ... as letters from '0' on). */
const letter=segment=>String.fromCharCode(48+segment);
function wayLines(segments,src,y,t,kind){
  const seen=new Set();
  for(const way of ways(segments[src],segments[y],t,kind,1,true)){
    const text=Array(segments[y].word.length).fill('.');
    for(const u of way.byX)text[u]=letter(src);for(const u of way.byY)text[u]=letter(y);
    seen.add(`way ${text.join('')}`);
  }
  return [...seen];
}
export function timingText({words,rounds,picks},arrows){
  const C=words[0].length,lines=words.map(word=>`word ${[...word].join('')}`),segments=words.map(word=>({word,sum:counts(word)}));
  if(rounds>1)throw Error('pistons that fire once in several cycles are not supported yet');
  for(const {arrow,y,way:{t}} of picks){
    const {src,kind}=arrows[arrow];
    lines.push(`move ${y} ${t} ${kind} ${src}`,...wayLines(segments,src,y,t,kind));
  }
  return lines.join('\n')+'\n';
}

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

/** The same when only the words are given: every push and pull that the pistons of any segment could make. */
export function freeText(words){
  const C=words[0].length,lines=['free',...words.map(word=>`word ${word.join('')}`)],segments=words.map(word=>({word,sum:counts(word)}));
  for(let y=0;y<words.length;y++)for(let t=0;t<C;t++)if(words[y][t])for(let src=0;src<words.length;src++)if(src!==y)for(const kind of ['push','pull']){
    const found=wayLines(segments,src,y,t,kind);
    if(found.length)lines.push(`move ${y} ${t} ${kind} ${src}`,...found);
  }
  return lines.join('\n')+'\n';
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
  const {pl,timing}=estimate(flyer.nodes.length,flyer.arrows,flyer.moves,cycle??usualCycle(flyer.moves));
  if(!timing.words)throw Error(`no timing (${timing.reason})`);
  const text=timingText(timing,flyer.arrows);
  if(only)process.stdout.write(text);
  else{
    console.log(`estimate: PL ${Math.round(pl)}`);
    const tool=fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url));
    process.stdout.write(execFileSync(tool,['build',...out?['-o',out]:[]],{input:text}));
  }
}
