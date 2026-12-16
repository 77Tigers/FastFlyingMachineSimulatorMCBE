// Builds every graph of a test set and compares built, estimated and best known PL.
//   node tools/graph_bench.mjs GRAPHS.json [--steps N] [--only TEXT] [--jobs N] [--save DIR]
//   node tools/graph_bench.mjs --collect MAX_SEGMENTS MAX_PL FLYER...    makes a test set of real flyers (best one per graph)
//   node tools/graph_bench.mjs --rebuild FLYER...    builds real flyers again from scratch: with their own timing, and with
//       only the words of their segments (any arrows). Takes --steps, --jobs and --save too.
// A test: {name, arrows: ["A>B 2"], cycle, known: best PL or null, flyer: a real one or null, aside: true if not to tune on}.
// Constructor score: sum of (built - target)^2, target = known PL or else the estimate; below target counts 0.
// Predictor score: sum of (best PL - estimate)^2 over graphs with a flyer; a build counts only if lighter than the estimate.
import {spawn,execFileSync} from 'node:child_process';
import {readFileSync,mkdirSync} from 'node:fs';
import {availableParallelism} from 'node:os';
import {fileURLToPath} from 'node:url';
import {estimate,flyersOf,usualCycle} from '../viewer/graph/estimate.js';
import {read} from '../viewer/graph/text.js';
import {shape} from './graph_build.mjs';
import {timingText,freeText} from '../viewer/graph/plan.js';

const tool=process.env.GC??fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url));
const args=process.argv.slice(2),option=(name,other)=>{const at=args.indexOf(name);return at<0?other:args.splice(at,2)[1];};
const own=flyer=>execFileSync(tool,['timing',flyer],{encoding:'utf8',stdio:['ignore','pipe','pipe']});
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
const all=async todo=>{await Promise.all(Array.from({length:jobs},async()=>{while(todo.length)await todo.shift()();}));};
const plOf=got=>{const found=got.match(/PL (\d+).* flies .* (\d+) ms, /);return found?{pl:Number(found[1]),ms:Number(found[2])}:{why:got};};
if(args[0]==='--rebuild'){
  console.log(`${'flyer'.padEnd(44)} N   bps   real  own timing  own words`);
  await all(args.slice(1).map(file=>async()=>{
    const name=file.split('/').slice(-2).join('/').replace('.flyer','');let text;
    try{text=own(file);}catch(error){console.log(`${name.padEnd(44)} ${String(error.stderr).trim().split('\n')[0].slice(0,90)}`);return;}
    const words=[...text.matchAll(/word ([01]+)/g)].map(found=>found[1]),real=Math.max(...JSON.parse(text.split('\n')[0].slice(6)));
    const out=kind=>save&&`${save}/${name.replace('/','_')}_${kind}.flyer`;
    const same=plOf(await build(text.split('\n').slice(1).join('\n'),out('timing'))),free=plOf(await build(freeText(words.map(word=>Uint8Array.from(word,Number))),out('words')));
    const show=got=>got.pl?`${got.pl} ${got.pl<real?'!':' '} ${(got.ms/1000).toFixed(1)}s`:`- ${got.why.slice(0,40)}`;
    console.log(`${name.padEnd(44)} ${String(words.length).padEnd(3)} ${(10*words[0].replaceAll('0','').length/words[0].length).toFixed(2)} ${String(real).padStart(5)}  ${show(same).padEnd(12)} ${show(free)}`);
  }));
  process.exit();
}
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
  row[to]=plOf(await build(row[from],save&&`${save}/${row.test.name}${to==='with'?'_own_timing':''}.flyer`));
}));
await all(todo);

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
