// Builds every graph of a test set and compares built, estimated and best known PL.
//   node tools/graph_bench.mjs GRAPHS.json [--steps N] [--only TEXT] [--jobs N] [--save DIR]
//   node tools/graph_bench.mjs --collect MAX_SEGMENTS MAX_PL FLYER...    makes a test set of real flyers (best one per graph)
// A test: {name, arrows: ["A>B 2"], cycle, known: best PL or null, flyer: a real one or null, aside: true if not to tune on}.
// Constructor score: sum of (built - target)^2, target = known PL or else the estimate; below target counts 0.
// Predictor score: sum of (best PL - estimate)^2 over graphs with a flyer; a build counts only if lighter than the estimate.
import {spawn,execFileSync} from 'node:child_process';
import {readFileSync,mkdirSync} from 'node:fs';
import {availableParallelism} from 'node:os';
import {fileURLToPath} from 'node:url';
import {estimate,flyersOf,usualCycle} from '../viewer/graph/estimate.js';
import {read} from '../viewer/graph/text.js';
import {timingText} from './graph_build.mjs';

const tool=fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url));
const args=process.argv.slice(2),option=(name,other)=>{const at=args.indexOf(name);return at<0?other:args.splice(at,2)[1];};
const own=flyer=>execFileSync(tool,['timing',flyer],{encoding:'utf8',stdio:['ignore','pipe','pipe']});
const letters=[...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'];

/** The same text for the same graph, however its segments are named. */
function shape(n,arrows){
  let best=null;
  (function go(order){
    if(order.length<n){for(let i=0;i<n;i++)if(!order.includes(i))go([...order,i]);return;}
    const text=arrows.map(([a,k,b,m])=>`${letters[order[a]]}${k}${letters[order[b]]} ${m}`).sort().join('|');
    if(best===null||text<best)best=text;
  })([]);
  return best;
}

if(args[0]==='--collect'){
  const [,most,limit,...files]=args,found=new Map();
  for(const file of files){
    let text;try{text=own(file);}catch{continue;}
    if(!text)continue;
    const loads=JSON.parse(text.split('\n')[0].slice(6)),n=loads.length,pl=Math.max(...loads);
    if(n>most||pl>limit||n<2)continue;
    const cycle=text.match(/word (\S+)/)[1].length,count=new Map();
    for(const [,y,kind,x] of text.matchAll(/move (\d+) \d+ (\w+) (\d+)/g)){const id=`${x}${kind==='push'?'>':'<'}${y}`;count.set(id,(count.get(id)??0)+1);}
    const arrows=[...count].map(([id,m])=>[Number(id[0]),id[1],Number(id[2]),m]),key=shape(n,arrows)+cycle;
    if(!found.has(key)||found.get(key).known>pl)found.set(key,{name:file.split('/').at(-1).replace('.flyer',''),arrows:shape(n,arrows).split('|'),cycle,known:pl,flyer:file});
  }
  console.log('[\n'+[...found.values()].sort((a,b)=>a.arrows.length-b.arrows.length).map(test=>JSON.stringify(test)).join(',\n')+'\n]');
  process.exit();
}

const steps=option('--steps'),only=option('--only'),jobs=Number(option('--jobs',Math.max(1,Math.round(availableParallelism()/8)))),save=option('--save');
if(save)mkdirSync(save,{recursive:true});
const build=(text,out)=>new Promise(done=>{
  const child=spawn(tool,['build',...steps?['--steps',steps]:[],...out?['-o',out]:[]]);let got='';
  child.stdout.on('data',part=>{got+=part;});child.on('close',()=>done(got.trim().split('\n')[0]));child.stdin.end(text);
});
const rows=[],tests=JSON.parse(readFileSync(args[0])).filter(test=>!only||test.name.includes(only));
for(const test of tests){
  const {nodes,arrows}=read(JSON.stringify({arrows:test.arrows})),names=nodes.map(node=>node.name);
  const [{nodes:{length:n},arrows:list,moves}]=flyersOf(names.length,arrows.map(a=>({...a,src:names.indexOf(a.src),dst:names.indexOf(a.dst)})));
  const began=performance.now(),{pl,timing}=estimate(n,list,moves,test.cycle??usualCycle(moves)),ms=performance.now()-began;
  const row={test,n,moves,estimate:pl===null?null:Math.round(pl),ms,text:null,real:null};rows.push(row);
  try{row.text=timing.words?timingText(timing,list):null;}catch{/* not supported */}
  if(test.flyer)row.real=own(test.flyer).split('\n').slice(1).join('\n');
}
const todo=rows.flatMap(row=>[['made','text'],['with','real']].filter(([,from])=>row[from]).map(([to,from])=>async()=>{
  const got=await build(row[from],save&&`${save}/${row.test.name}${to==='with'?'_own_timing':''}.flyer`),pl=got.match(/PL (\d+).* flies .* (\d+) ms, /);
  row[to]=pl?{pl:Number(pl[1]),ms:Number(pl[2])}:{why:got};
}));
await Promise.all(Array.from({length:jobs},async()=>{while(todo.length)await todo.shift()();}));

const sum={tune:[0,0,0],aside:[0,0,0]},show=got=>got?got.pl??'-':'';
console.log(`${'graph'.padEnd(34)} N  bps   known  est  built  own timing`);
for(const {test,n,moves,estimate,ms,made,with:real} of rows){
  const best=Math.min(made?.pl??Infinity,real?.pl??Infinity),target=test.known??estimate,total=sum[test.aside?'aside':'tune'];
  const gap=Math.max(0,Math.min(best,100)-target),lightest=Math.min(test.known??Infinity,best<estimate?best:Infinity);
  total[0]+=gap**2;total[2]++;if(lightest<Infinity)total[1]+=(lightest-estimate)**2;
  const slow=made?.ms>ms+1000?`  slow: ${made.ms} ms, estimate ${ms.toFixed(0)} ms`:'';
  console.log(`${(test.aside?'*':'')+test.name}`.slice(0,34).padEnd(34),String(n).padEnd(2),(10*moves/(test.cycle??usualCycle(moves))).toFixed(2).padEnd(5),
    String(test.known??'').padStart(5),String(estimate??'-').padStart(5),String(show(made)).padStart(5),String(show(real)).padStart(7),
    `  ${gap?`gap ${gap}`:best<test.known?`BETTER by ${test.known-best}`:''}${slow}${made?.why?`  ${made.why}`:made?'':'  no timing'}${real?.why?`  own: ${real.why}`:''}`);
}
for(const [name,[a,b,n]] of Object.entries(sum))if(n)console.log(`${name}: ${n} graphs, constructor ${a}, predictor ${b}`);
