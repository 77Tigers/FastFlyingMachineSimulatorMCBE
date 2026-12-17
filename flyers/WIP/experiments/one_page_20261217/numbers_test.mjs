// Which numbers should the graph show after a change, before the flyer is built? For bank flyers up to PL20:
// turn one push into a pull or back, build the new graph from the flyer (as Build does), and compare
// what each way of guessing said with the loads that the built flyer has, segment by segment.
// node flyers/WIP/experiments/one_page_20261217/numbers_test.mjs [JOBS] [PER_FLYER]  (needs target/release/graph-construct)
import {pathToFileURL} from 'node:url';import {execFile} from 'node:child_process';import {promisify} from 'node:util';
import {readdirSync,writeFileSync,mkdirSync,appendFileSync} from 'node:fs';import {join} from 'node:path';
const root=new URL('../../../../',import.meta.url).pathname.replace(/^\/(\w:)/,'$1'),run=promisify(execFile);
const {estimate}=await import(pathToFileURL(join(root,'viewer/graph/estimate.js')));
const {timingText}=await import(pathToFileURL(join(root,'viewer/graph/plan.js')));
const JOBS=+(process.argv[2]??7),PER=+(process.argv[3]??3),tool=join(root,'target/release/graph-construct'),out=join(root,'target/numbers_test');
mkdirSync(out,{recursive:true});
const log=join(out,'results.jsonl');writeFileSync(log,'');

const files=readdirSync(join(root,'flyers/bank')).filter(d=>/^pl\d+$/.test(d)&&+d.slice(2)<=20)
  .flatMap(d=>readdirSync(join(root,'flyers/bank',d)).filter(f=>f.endsWith('.flyer')).map(f=>join(root,'flyers/bank',d,f)));
const cases=[];
for(const file of files){
  let text;try{text=(await run(tool,['timing',file])).stdout;}catch{continue;}
  const loads=JSON.parse(/loads (\[.*\])/.exec(text)[1]),words=[...text.matchAll(/^word (\d+)/gm)].map(m=>Uint8Array.from(m[1],Number));
  const arrows=[...text.matchAll(/^arrow (\d+) (\w+) (\d+) (\d+)/gm)].map(m=>({dst:+m[1],kind:m[2],src:+m[3],moves:+m[4]}));
  const count=words.length,cycle=words[0].length,moves=words[0].reduce((a,b)=>a+b,0);
  if(arrows.some(a=>arrows.some(b=>b!==a&&b.src===a.src&&b.dst===a.dst&&b.kind===a.kind)))continue;
  const before=estimate(count,arrows,moves,cycle,{prefer:words});
  if(!before.loads)continue;
  // Flips spread over the arrows, the same ones every time.
  const order=arrows.map((_,i)=>i).filter(i=>!arrows.some(b=>b.src===arrows[i].src&&b.dst===arrows[i].dst&&b.kind!==arrows[i].kind));
  for(let k=0;k<Math.min(PER,order.length);k++){
    const j=order[Math.floor(k*order.length/Math.min(PER,order.length))];
    const changed=arrows.map((a,i)=>i===j?{...a,kind:a.kind==='push'?'pull':'push'}:a);
    const after=estimate(count,changed,moves,cycle,{prefer:words});
    if(!after.loads||!after.timing.words)continue;
    cases.push({file,count,arrows,changed,j,real:loads,before,after});
  }
}
console.log(files.length,'flyers,',cases.length,'changes to build');

let next=0,done=0;
async function worker(){
  for(;next<cases.length;){
    const c=cases[next],id=next++,timing=join(out,`${id}.txt`);
    writeFileSync(timing,timingText(c.after.timing,c.changed));
    let built=null;
    try{
      const {stdout}=await run(tool,['build','--from',c.file,'--timing',timing],{maxBuffer:1<<24});
      const m=/built: PL (\d+), loads (\[[^\]]*\]), (flies|DOES NOT FLY)/.exec(stdout);if(m)built={pl:+m[1],loads:JSON.parse(m[2]),flies:m[3]==='flies'};
    }catch{}
    const {src,dst}=c.changed[c.j];
    appendFileSync(log,JSON.stringify({file:c.file.slice(root.length),j:c.j,src,dst,real:c.real,before:c.before.loads,after:c.after.loads,
      beforeWords:c.before.timing.words?.map(w=>w.join('')),afterWords:c.after.timing.words.map(w=>w.join('')),built})+'\n');
    if(++done%10===0)console.log(done,'built');
  }
}
await Promise.all(Array.from({length:JOBS},worker));
console.log('done:',log);
