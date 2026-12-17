// Does a timing that keeps the words of the flyer in view build better from that flyer? For bank flyers up to PL20:
// turn one push into a pull or back, then build from the flyer with the timing of the free search and with the one that prefers the flyer's words.
// node flyers/WIP/experiments/one_page_20261217/prefer_test.mjs [JOBS] [PER_FLYER]  (needs target/release/graph-construct)
import {pathToFileURL} from 'node:url';import {execFile} from 'node:child_process';import {promisify} from 'node:util';
import {readdirSync,writeFileSync,mkdirSync,appendFileSync} from 'node:fs';import {join} from 'node:path';
const root=new URL('../../../../',import.meta.url).pathname.replace(/^\/(\w:)/,'$1'),run=promisify(execFile);
const {estimate}=await import(pathToFileURL(join(root,'viewer/graph/estimate.js')));
const {timingText}=await import(pathToFileURL(join(root,'viewer/graph/plan.js')));
const JOBS=+(process.argv[2]??7),PER=+(process.argv[3]??3),tool=join(root,'target/release/graph-construct'),out=join(root,'target/prefer_test');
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
    // Flips spread over the arrows, the same ones every time.
  const order=arrows.map((_,i)=>i).filter(i=>!arrows.some(b=>b.src===arrows[i].src&&b.dst===arrows[i].dst&&b.kind!==arrows[i].kind));
  for(let k=0;k<Math.min(PER,order.length);k++){
    const j=order[Math.floor(k*order.length/Math.min(PER,order.length))];
    const changed=arrows.map((a,i)=>i===j?{...a,kind:a.kind==='push'?'pull':'push'}:a);
    const after=estimate(count,changed,moves,cycle,{prefer:words}),free=estimate(count,changed,moves,cycle);
    if(!after.timing.words||!free.timing.words)continue;
    cases.push({file,count,changed,j,real:loads,after,free});
  }
}
console.log(files.length,'flyers,',cases.length,'changes to build');

let next=0,done=0;
async function build(file,timing,name){
  const path=join(out,name);writeFileSync(path,timingText(timing.timing,timing.arrows));
  try{
    const {stdout}=await run(tool,['build','--from',file,'--timing',path],{maxBuffer:1<<24});
    const m=/built: PL (\d+), loads (\[[^\]]*\]), (flies|DOES NOT FLY)/.exec(stdout);return m&&{pl:+m[1],loads:JSON.parse(m[2]),flies:m[3]==='flies'};
  }catch{return null;}
}
async function worker(){
  for(;next<cases.length;){
    const c=cases[next],id=next++;
    const same=c.after.timing.words.every((w,i)=>w.join('')===c.free.timing.words[i].join(''));
    const preferred=await build(c.file,{timing:c.after.timing,arrows:c.changed},`${id}p.txt`),free=same?preferred:await build(c.file,{timing:c.free.timing,arrows:c.changed},`${id}f.txt`);
    appendFileSync(log,JSON.stringify({file:c.file.slice(root.length),j:c.j,real:c.real,same,estimate:[c.free.pl,c.after.pl],preferred,free})+'\n');
    if(++done%10===0)console.log(done,'built');
  }
}
await Promise.all(Array.from({length:JOBS},worker));
console.log('done:',log);
