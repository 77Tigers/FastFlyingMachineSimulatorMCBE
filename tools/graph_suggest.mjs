// Suggestions for a carry graph (viewer/graph/suggest.js), and a fair test of the suggesters against random changes.
//   node tools/graph_suggest.mjs [--cycle RT] "A>B 3" "B<A 1" ...     the suggestions for one graph
//   node tools/graph_suggest.mjs --test FILE... [--budget 80] [--jobs 7] [--only NAME,NAME] [--most 40] [--build] [--verify K] [--quick]
// --test takes .flyer files (their graph and words, from target/release/graph-construct timing) and logs of graphs (.jsonl lines with
// arrows and cycle, complete graphs only, `--most` evenly spread of each). Every way of choosing changes gets the same search and the same
// number of estimates: what the website uses (all suggesters and random changes, taking turns), all suggesters alone, random changes alone,
// and the website's mix but one suggester, for each one. A suggester that the others do as well without, or that random changes beat,
// has no place in suggest.js. Only the push limit of a built flyer counts in the end: --build builds
// the graph and the best suggestion of each way (from the flyer if there is one, as Build on the website does), and a suggestion only counts
// if it builds lighter than both the flyer and the graph built without the change; --verify K builds the K best suggestions by the estimate
// (1 with --build) and keeps the lightest. --quick: only the website's mix, all suggesters and random changes.
import {Worker,isMainThread,parentPort,workerData} from 'node:worker_threads';
import {execFileSync} from 'node:child_process';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {suggest,smartChanges,randomChanges,compare,describe as describeSteps,SUGGESTERS} from '../viewer/graph/suggest.js';
import {usualCycle} from '../viewer/graph/estimate.js';
import {estimate} from './constructor.mjs';
import {names} from './graph_build.mjs';

const tool=fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url));
const textOf=({src,dst,kind,moves})=>`${names[src]}${kind==='push'?'>':'<'}${names[dst]} ${moves}`;
/** Arrows from texts like "A>B 3", with the number of segments and of moves per segment. */
function parse(list){
  const found=list.map(text=>/^(\w)([<>])(\w) (\d+)$/.exec(text.trim())).filter(Boolean);
  const arrows=found.map(([,a,k,b,m])=>({src:names.indexOf(a),dst:names.indexOf(b),kind:k==='>'?'push':'pull',moves:Number(m)}));
  const count=Math.max(...arrows.flatMap(a=>[a.src,a.dst]))+1,got=Array(count).fill(0);
  for(const {dst,moves} of arrows)got[dst]+=moves;
  return {count,arrows,moves:Math.max(...got),complete:got.every(n=>n===got[0])};
}
const describe=did=>describeSteps(did,i=>names[i]);

/** The graphs to test on. */
function graphsOf(files,most){
  const out=[];
  for(const file of files){
    if(file.endsWith('.flyer')){
      let text;try{text=execFileSync(tool,['timing',file],{encoding:'utf8',stdio:['ignore','pipe','ignore']});}catch{continue;}
      const words=[...text.matchAll(/^word (\d+)/gm)].map(m=>[...m[1]].map(Number));
      // A flyer's timing has its moves, one line each: an arrow counts those of a source, victim and kind. Two pistons for one move: left out.
      const moves=[...text.matchAll(/^move (\d+) (\d+) (\w+) (\d+)/gm)],arrows=[],same=new Set();
      for(const [,dst,tick,kind,src] of moves){
        if(same.has(`${dst} ${tick}`))arrows.length=0;same.add(`${dst} ${tick}`);
        const arrow=arrows.find(a=>a.dst===+dst&&a.src===+src&&a.kind===kind);
        if(arrow)arrow.moves++;else arrows.push({dst:+dst,kind,src:+src,moves:1});
      }
      if(words.length<2||words.length>16||!arrows.length||same.size<moves.length)continue;
      out.push({name:file.replace(/\\/g,'/').split('/').slice(-2).join('/'),file,real:Math.max(...JSON.parse(/loads (\[.*\])/.exec(text)[1])),
        count:words.length,arrows,moves:words[0].reduce((a,b)=>a+b,0),cycle:words[0].length,prefer:words});
    }else{
      const lines=readFileSync(file,'utf8').trim().split('\n').map(line=>JSON.parse(line)).filter(one=>one.arrows&&one.cycle);
      const graphs=lines.map(one=>({...parse(one.arrows),cycle:one.cycle,name:`${file.split(/[\\/]/).pop()}:${one.name??''}`}))
        .filter(g=>g.complete&&g.count>=3&&g.count<=14&&2*g.moves<g.cycle);
      const seen=new Set(),unique=graphs.filter(g=>{const key=g.arrows.map(textOf).sort().join();return !seen.has(key)&&seen.add(key);});
      for(let k=0;k<Math.min(most,unique.length);k++)out.push(unique[Math.floor(k*unique.length/Math.min(most,unique.length))]);
    }
  }
  return out;
}

const ways=(only,quick)=>{
  const all=Object.keys(SUGGESTERS).filter(name=>!only||only.includes(name));
  return {all,list:['page','suggesters','random',...all.length>1&&!quick?all.map(name=>`without ${name}`):[]]};
};
/** The push limit of a flyer built for this timing, from the graph's flyer if it has one; null if none flies. */
function built(graph,result,arrows,id){
  if(!result?.timing?.words)return null;
  const dir=fileURLToPath(new URL('../target/suggest_test/',import.meta.url)),file=`${dir}${id}.txt`;
  mkdirSync(dir,{recursive:true});writeFileSync(file,result.timing.text);
  try{
    const got=execFileSync(tool,['build',...graph.file?['--from',graph.file]:[],'--timing',file],{encoding:'utf8',stdio:['ignore','pipe','ignore'],maxBuffer:1<<24});
    const found=/built: PL (\d+), .*flies/.exec(got);return found?Number(found[1]):null;
  }catch{return null;}
}
function changesFor(way,all){
  if(way==='random')return (graph,result,facts,seed,per)=>randomChanges(graph,result,facts,seed).slice(0,per*(Object.keys(SUGGESTERS).length+1));
  if(way==='suggesters')return smartChanges(all,{random:false});
  if(way==='page')return smartChanges(all);
  return smartChanges(all.filter(name=>`without ${name}`!==way));
}

if(!isMainThread){
  const {graph,way,all,budget,build,verify,id}=workerData;
  const t=Date.now(),prefer=graph.prefer??[],first=estimate(graph.count,graph.arrows,graph.moves,graph.cycle,{steps:20000,prefer});
  if(way==='unchanged')parentPort.postMessage({built:built(graph,first,graph.arrows,id)});
  const search=suggest(graph,{estimate,start:first,changes:changesFor(way,all),budget,prefer}),pl=first.pl===null?null:Math.round(first.pl);
  const found=[];let next;
  while(way!=='unchanged'&&!(next=search.next()).done)found.push(next.value);
  found.sort((a,b)=>compare(a.score,b.score)||a.did.length-b.did.length);
  if(way!=='unchanged'){
    const tried=build?found.slice(0,verify).map((one,k)=>({one,built:built(graph,one.result,one.graph.arrows,`${id}_${k}`)})):[];
    const lightest=tried.filter(t=>t.built!==null).sort((a,b)=>a.built-b.built)[0],best=lightest?.one??found[0];
    parentPort.postMessage({pl,used:next.value,drop:best?pl-best.score.pl:0,found:found.length,ms:Date.now()-t,did:best?describe(best.did):'',by:best?.by??[],
      built:lightest?.built??null,tried:tried.map(t=>t.built)});
  }
}else{
  const args=process.argv.slice(2),option=(name,value)=>{const at=args.indexOf(name);return at<0?value:args.splice(at,2)[1];};
  const budget=Number(option('--budget',80)),jobs=Number(option('--jobs',7)),only=option('--only')?.split(','),most=Number(option('--most',40)),cycleArg=option('--cycle');
  const flag=name=>{const at=args.indexOf(name);return at>=0&&!!args.splice(at,1);},verify=Number(option('--verify',0)),build=flag('--build')||verify>0,quick=flag('--quick');
  if(args[0]==='--test'){
    const graphs=graphsOf(args.slice(1),most),{all,list}=ways(only,quick),tasks=[],unchanged=new Map();
    for(const graph of graphs)for(const way of build?['unchanged',...list]:list)tasks.push({graph,way,id:tasks.length});
    console.log(`${graphs.length} graphs, ${list.length} ways, ${budget} estimates each`);
    const results=new Map(list.map(way=>[way,[]]));let next=0,done=0;
    await Promise.all(Array.from({length:jobs},async()=>{
      while(next<tasks.length){
        const task=tasks[next++];
        const got=await new Promise((resolve,reject)=>{const w=new Worker(new URL(import.meta.url),{workerData:{graph:task.graph,way:task.way,all,budget,build,verify:verify||1,id:task.id}});w.once('message',resolve);w.once('error',reject);});
        if(task.way==='unchanged')unchanged.set(task.graph,got.built);
        else results.get(task.way).push({...got,graph:task.graph});
        if(++done%25===0)process.stderr.write(`${done}/${tasks.length}\n`);
      }
    }));
    for(const way of list){
      const rows=results.get(way),hit=rows.filter(r=>r.drop>0);
      // Built: lighter than the flyer and than the graph built without the change.
      const gain=r=>{const without=Math.min(r.graph.real??Infinity,unchanged.get(r.graph)??Infinity);return r.built!==null&&without<Infinity?Math.max(0,without-r.built):0;};
      const real=build?`; built lighter for ${rows.filter(r=>gain(r)>0).length} (by ${rows.reduce((s,r)=>s+gain(r),0)})`:'';
      console.log(`${way.padEnd(22)} estimate lower for ${String(hit.length).padStart(3)} of ${rows.length} (by ${rows.reduce((s,r)=>s+r.drop,0)})${real}, ${(rows.reduce((s,r)=>s+r.found,0)/rows.length).toFixed(1)} suggestions each, ${(rows.reduce((s,r)=>s+r.ms,0)/rows.length/1000).toFixed(1)} s`);
    }
    if(build)for(const way of list)for(const r of results.get(way))if(r.built!==null)
      console.log(`  ${way}: ${r.graph.name}: flyer ${r.graph.real??'-'}, built without change ${unchanged.get(r.graph)??'-'}, suggestions ${r.tried.join(' ')} (estimate ${r.pl} -> ${r.pl-r.drop}): ${r.did}`);
    const by=new Map();for(const r of results.get('page'))for(const name of r.by)by.set(name,(by.get(name)??0)+1);
    console.log('steps of the best suggestions by suggester:',[...by].map(([k,v])=>`${k} ${v}`).join(', '));
  }else{
    const graph=parse(args);if(!graph.complete)throw Error('Every segment needs the same number of moves');
    graph.cycle=Number(cycleArg??usualCycle(graph.moves));
    for(const found of suggest(graph,{estimate,budget}))console.log(`PL ${found.score.pl}: ${describe(found.did)}  (${found.by.join(', ')})\n   ${found.graph.arrows.map(textOf).join(' ')}`);
  }
}
