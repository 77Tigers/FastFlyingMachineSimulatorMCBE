// Looks for light graphs: estimates every graph in which all segments play the same part, and builds the best.
//   node tools/graph_explore.mjs SEGMENTS MOVES CYCLE [--most PL] [--build N] [--seconds S] [--save DIR] [--json OUT] [--log OUT]
// Segment i gets its pushes and pulls from the segments i+1, i+2, ... around the ring, the same for every i.
// --build N: the N best by estimate go through the constructor. --json adds them to a test set for graph_bench.mjs,
// --log adds a line of JSON per built graph (what is in there already is not built again).
import {Worker,isMainThread,parentPort,workerData} from 'node:worker_threads';
import {execFileSync} from 'node:child_process';
import {readFileSync,writeFileSync,appendFileSync,mkdirSync,existsSync} from 'node:fs';
import {availableParallelism} from 'node:os';
import {fileURLToPath} from 'node:url';
import {estimate} from '../viewer/graph/estimate.js';
import {names} from './graph_build.mjs';
import {timingText} from '../viewer/graph/plan.js';

/** `share[2*(d-1)+k]`: how many of its moves a segment gets from the one d further, as pushes (k=0) or pulls (1). */
const ring=(n,share)=>share.flatMap((moves,j)=>moves?Array.from({length:n},(_,dst)=>
  ({src:(dst+1+(j>>1))%n,dst,kind:j%2?'pull':'push',moves})):[]);

if(!isMainThread){
  const {n,moves,cycle,end}=workerData;
  parentPort.on('message',share=>{
    if(Date.now()>end)return parentPort.postMessage({share,late:true});
    const arrows=ring(n,share),{pl,timing}=estimate(n,arrows,moves,cycle,{steps:20000});
    let text=null;try{if(timing.words)text=timingText(timing,arrows);}catch{/* not supported */}
    parentPort.postMessage({share,pl:text&&pl!==null?Math.round(pl):null,text});
  });
}else{
  const args=process.argv.slice(2),option=(name,other)=>{const at=args.indexOf(name);return at<0?other:args.splice(at,2)[1];};
  const most=Number(option('--most',99)),build=Number(option('--build',0)),seconds=Number(option('--seconds',5)),save=option('--save'),json=option('--json'),log=option('--log');
  const [n,moves,cycle]=args.map(Number),shares=[],seen=new Set();
  const units=Array.from({length:n-1},(_,i)=>i+1).filter(u=>{let a=u,b=n;while(b)[a,b]=[b,a%b];return a===1;});
  (function go(share,left){
    if(share.length===2*(n-1)-1){
      share=[...share,left];
      // The same graph when the ring is walked in other steps.
      const same=units.map(u=>{const other=Array(share.length);share.forEach((k,j)=>{other[2*(((j>>1)+1)*u%n-1)+j%2]=k;});return other.join();}).sort()[0];
      if(!seen.has(same)){seen.add(same);shares.push(share);}
      return;
    }
    for(let k=0;k<=left;k++)go([...share,k],left-k);
  })([],moves);
  shares.sort((a,b)=>a.filter(Boolean).length-b.filter(Boolean).length);
  const end=Date.now()+seconds*1000,found=[];let late=0,at=0;
  await Promise.all(Array.from({length:Math.min(shares.length,availableParallelism()-2)},()=>new Promise(done=>{
    const worker=new Worker(fileURLToPath(import.meta.url),{workerData:{n,moves,cycle,end}});
    const next=()=>{const share=shares[at++];if(share)worker.postMessage(share);else worker.terminate().then(done);};
    worker.on('message',got=>{if(got.late)late++;else if(got.pl!==null&&got.pl<=most)found.push(got);next();});next();
  })));
  found.sort((a,b)=>a.pl-b.pl||a.share.filter(Boolean).length-b.share.filter(Boolean).length||(a.share.join()<b.share.join()?-1:1));
  console.log(`${n} segments, ${(10*moves/cycle).toFixed(2)} bps: ${shares.length} graphs${late?`, ${late} not looked at`:''}, ${found.length} with a timing${most<99?` and PL <= ${most}`:''}`);
  const tool=fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url)),tests=[];
  if(save)mkdirSync(save,{recursive:true});
  const logged=new Map(log&&existsSync(log)?readFileSync(log,'utf8').trim().split('\n').map(line=>JSON.parse(line)).map(one=>[one.name,one]):[]);
  for(const [i,{share,pl,text}] of found.entries()){
    if(i>=Math.max(build,20))break;
    const arrows=ring(n,share),first=arrows.filter(a=>a.dst===0).map(a=>`${names[a.src]}${a.kind==='push'?'>':'<'}A ${a.moves}`).join('  ');
    const name=`ring${n}_${moves}in${cycle}_${share.join('')}`;
    let built='';
    if(i<build){
      const list=arrows.map(a=>`${names[a.src]}${a.kind==='push'?'>':'<'}${names[a.dst]} ${a.moves}`);
      built=logged.get(name)?.built;
      if(!built){
        const got=execFileSync(tool,['build',...save?['-o',`${save}/${name}.flyer`]:[]],{input:text,encoding:'utf8'}).trim().split('\n')[0];
        built=got.includes(', flies')?got.replace(/, flies.*/,'').replace('built: ',''):got;
        if(log)appendFileSync(log,JSON.stringify({name,arrows:list,cycle,estimate:pl,built})+'\n');
      }
      tests.push({name,arrows:list,cycle});
    }
    console.log(`  est ${String(pl).padStart(2)}  ${first.padEnd(40)} ${built}`);
  }
  if(json){
    const old=existsSync(json)?JSON.parse(readFileSync(json)):[],have=new Set(old.map(t=>t.name));
    writeFileSync(json,'[\n'+[...old,...tests.filter(t=>!have.has(t.name))].map(t=>JSON.stringify(t)).join(',\n')+'\n]\n');
  }
}
