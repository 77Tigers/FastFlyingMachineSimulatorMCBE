// Which changes of a graph make its flyer lighter? For each graph: a flyer (a bank flyer, or the lightest of three builds of a logged
// graph), then every change that a suggester proposes plus a fair sample of all others, each built from that flyer as Build does.
// Writes one line per change: who proposes it, the estimate before and after, the loads of the flyer and of the built one. Graphs that
// are in OUT already are left out, so that it can go on after a stop.
// node flyers/WIP/experiments/one_page_20261217/change_study.mjs OUT.jsonl [JOBS] [LOG_GRAPHS] [RANDOM_PER_GRAPH]
import {pathToFileURL} from 'node:url';import {execFileSync} from 'node:child_process';import {Worker,isMainThread,parentPort,workerData} from 'node:worker_threads';
import {readdirSync,readFileSync,writeFileSync,mkdirSync,appendFileSync,existsSync} from 'node:fs';import {join} from 'node:path';
const root=new URL('../../../../',import.meta.url).pathname.replace(/^\/(\w:)/,'$1'),imp=p=>import(pathToFileURL(join(root,p)));
const {estimate}=await imp('viewer/graph/estimate.js'),{timingText}=await imp('viewer/graph/plan.js');
const {SUGGESTERS,factsOf,randomChanges,keyOf}=await imp('viewer/graph/suggest.js');
const [OUT,JOBS='7',LOGGED='30',RANDOM='30']=process.argv.slice(2),tool=join(root,'target/release/graph-construct'),dir=join(root,'target/change_study');
mkdirSync(dir,{recursive:true});
const names=[...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'],PER=6; // PER: changes from each suggester, the most promising

const run=args=>{try{return execFileSync(tool,args,{encoding:'utf8',stdio:['ignore','pipe','ignore'],maxBuffer:1<<26});}catch{return '';}};
const builtOf=out=>{const m=/built: PL (\d+), loads (\[[^\]]*\]), (flies|DOES NOT FLY)/.exec(out);return m&&m[3]==='flies'?JSON.parse(m[2]):null;};
function timingOf(file){
  const text=run(['timing',file]);if(!text)return null;
  const words=[...text.matchAll(/^word (\d+)/gm)].map(m=>[...m[1]].map(Number));
  const arrows=[...text.matchAll(/^arrow (\d+) (\w+) (\d+) (\d+)/gm)].map(m=>({dst:+m[1],kind:m[2],src:+m[3],moves:+m[4]}));
  return {loads:JSON.parse(/loads (\[.*\])/.exec(text)[1]),words,arrows};
}

if(!isMainThread){
  const {entry,g}=workerData,say=line=>parentPort.postMessage(line);
  let flyer=entry.file,graph=entry.graph;
  if(!flyer){ // the lightest of three builds from nothing
    const e=estimate(graph.count,graph.arrows,graph.moves,graph.cycle);
    if(e.timing.words){
      const t=join(dir,`g${g}.txt`);writeFileSync(t,timingText(e.timing,graph.arrows));
      const best=[1,2,3].map(seed=>({seed,loads:builtOf(run(['build','--timing',t,'--seed',String(seed),'-o',join(dir,`g${g}_${seed}.flyer`)]))}))
        .filter(o=>o.loads).sort((a,b)=>Math.max(...a.loads)-Math.max(...b.loads))[0];
      if(best)flyer=join(dir,`g${g}_${best.seed}.flyer`);
    }
  }
  const t=flyer&&timingOf(flyer);
  if(t&&t.words.length<=12&&!t.arrows.some(a=>t.arrows.some(b=>b!==a&&b.src===a.src&&b.dst===a.dst&&b.kind===a.kind))){
    const words=t.words;graph={count:words.length,arrows:t.arrows,moves:words[0].reduce((a,b)=>a+b,0),cycle:words[0].length};
    const before=estimate(graph.count,graph.arrows,graph.moves,graph.cycle,{prefer:words});
    if(before.timing.words){
      // The changes: every one a suggester proposes, going by the estimate or by the flyer, and a sample of all others.
      const by=new Map(),add=(change,tag)=>{const k=keyOf({count:change.count,arrows:change.arrows});if(!by.has(k))by.set(k,{change,tags:new Set()});by.get(k).tags.add(tag);};
      for(const [how,facts] of [['estimate',factsOf(graph,before)],['flyer',factsOf(graph,before,t.loads)]])
        for(const [name,suggester] of Object.entries(SUGGESTERS))for(const change of suggester(graph,before,facts).slice(0,PER))add(change,`${name}/${how}`);
      randomChanges(graph,before,null,g+1).slice(0,+RANDOM).forEach(change=>add(change,'random'));
      // The flyer itself, built again the same way: how far a build goes without any change.
      const again=join(dir,`g${g}_same.txt`);writeFileSync(again,timingText(before.timing,graph.arrows));
      const same=builtOf(run(['build','--from',flyer,'--timing',again]));
      let n=0;
      for(const {change,tags} of by.values()){
        const after=estimate(change.count,change.arrows,graph.moves,graph.cycle,{prefer:words});if(!after.timing.words)continue;
        const file=join(dir,`g${g}_${n++}.txt`);writeFileSync(file,timingText(after.timing,change.arrows));
        const built=builtOf(run(['build','--from',flyer,'--timing',file]));
        say(JSON.stringify({graph:entry.name,count:graph.count,real:t.loads,same,before:before.loads,after:after.loads,tags:[...tags],did:change.did,grown:change.count-graph.count,built}));
      }
    }
  }
  say(null);
}else{
  // Graphs already in OUT are not done again (the last one may have been cut short).
  const done=new Set(existsSync(OUT)?readFileSync(OUT,'utf8').trim().split('\n').filter(Boolean).map(line=>JSON.parse(line).graph):[]);
  // The graphs: bank flyers up to PL20, then logged graphs that get a flyer built for them.
  const graphs=[];
  for(const d of readdirSync(join(root,'flyers/bank')).filter(d=>/^pl\d+$/.test(d)&&+d.slice(2)<=20))
    for(const f of readdirSync(join(root,'flyers/bank',d)).filter(f=>f.endsWith('.flyer')))graphs.push({name:`${d}/${f}`,file:join(root,'flyers/bank',d,f)});
  const log=readFileSync(join(root,'flyers/WIP/experiments/graph_constructor_20261216/built.jsonl'),'utf8').trim().split('\n').map(JSON.parse);
  const parsed=log.map(one=>{
    const list=one.arrows.map(a=>/(\w)([<>])(\w) (\d+)/.exec(a)),count=Math.max(...list.flatMap(m=>[names.indexOf(m[1]),names.indexOf(m[3])]))+1;
    const arrows=list.map(m=>({src:names.indexOf(m[1]),dst:names.indexOf(m[3]),kind:m[2]==='>'?'push':'pull',moves:+m[4]})),got=Array(count).fill(0);
    arrows.forEach(a=>{got[a.dst]+=a.moves;});
    return {count,arrows,cycle:one.cycle,moves:got[0],ok:got.every(n=>n===got[0])&&count>=3&&count<=12};
  }).filter(g=>g.ok);
  const seen=new Set(),unique=parsed.filter(g=>{const k=keyOf(g);return !seen.has(k)&&seen.add(k);});
  for(let k=0;k<+LOGGED;k++)graphs.push({name:`log ${k}`,graph:unique[Math.floor(k*unique.length/+LOGGED)]});
  const todo=graphs.filter(entry=>!done.has(entry.name));
  let next=0,lines=0;
  await Promise.all(Array.from({length:+JOBS},async()=>{
    while(next<todo.length){
      const entry=todo[next++],g=graphs.indexOf(entry);
      await new Promise(resolve=>{
        const w=new Worker(new URL(import.meta.url),{workerData:{entry,g}});
        w.on('message',line=>{if(line===null)return resolve();appendFileSync(OUT,line+'\n');if(++lines%100===0)console.log(lines,'changes built');});
        w.on('error',error=>{console.log(entry.name,error.message);resolve();});
      });
    }
  }));
  console.log('done',lines);
}
