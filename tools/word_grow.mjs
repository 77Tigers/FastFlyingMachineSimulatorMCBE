// Looks for light flyers by growing them from a small core: the last segments that were added are helpers, whose weight hardly counts. They take work
// over from the others. Then they have to become light too, with new helpers.
//   node tools/word_grow.mjs MOVES CYCLE LOG [--minutes 60] [--most 16] [--free 5] [--keep 24] [--steps 60000] [--save DIR] [--any] [--seeds LOG,LOG] [--exe FILE]
// Every size has its own best sets. LOG: lines of JSON {words, cycle, helpers, loads, score, flyer}; words and loads in the same order, the helpers last. A flyer that is also
// light with its helpers counted is built again without helpers (helpers: 0). --seeds: logs of word_evolve.mjs to begin with.
import {spawn} from 'node:child_process';
import {readFileSync,appendFileSync,existsSync,mkdirSync,writeFileSync,rmSync} from 'node:fs';
import {wordsOf} from '../viewer/graph/timing.js';
import {freeText} from '../viewer/graph/plan.js';

const args=process.argv.slice(2),option=(name,other)=>{const at=args.indexOf(name);return at<0?other:args.splice(at,2)[1];};
const any=args.includes('--any')&&!!args.splice(args.indexOf('--any'),1);
const end=Date.now()+60000*Number(option('--minutes',60)),most=Number(option('--most',16)),free=Number(option('--free',5)),keep=Number(option('--keep',24)),steps=Number(option('--steps',60000)),seeds=option('--seeds','').split(',').filter(Boolean),save=option('--save','target/grow');
const exe=option('--exe','target/release/graph-construct'+(process.platform==='win32'?'.exe':'')),[m,c,log]=args,moves=Number(m),cycle=Number(c);mkdirSync(save,{recursive:true});
const all=wordsOf(cycle,moves).map(word=>word.join('')).filter(word=>any||[...word].every((on,t)=>on==='0'||t%2===0));
const inRow=all.filter(word=>[...word].filter((on,t)=>on==='1'&&word[(t+2)%cycle]==='0').length===1);
const random=n=>Math.floor(Math.random()*n),word=()=>random(4)?inRow[random(inRow.length)]:all[random(all.length)];
const turn=(word,r)=>word.slice(r)+word.slice(0,r);
/** The same for the same words in another order or at another time; the helpers apart. */
const key=(words,helpers)=>Array.from({length:cycle},(_,r)=>{const all=words.map(word=>turn(word,r)),n=words.length-helpers;return all.slice(0,n).sort().join()+'|'+all.slice(n).sort().join();}).sort()[0];
/** How heavy the segments that count are: that of the heaviest, and a little for every other one. */
const score=(loads,helpers)=>Math.log(loads.slice(0,loads.length-helpers).reduce((sum,load)=>sum+3**load,0))/Math.log(3);
const pools=new Map(),pool=n=>pools.get(n)??pools.set(n,[]).get(n),ids=new Map();let record=Infinity,number=0,built=0;
const add=one=>{
  const list=pool(one.helpers?one.words.length-one.helpers:-one.words.length),id=key(one.words,one.helpers),old=ids.get(id);
  if(old&&old.score<=one.score)return false;
  if(old)list.splice(list.indexOf(old),1);
  ids.set(id,one);list.push(one);list.sort((a,b)=>a.score-b.score);
  for(const gone of list.splice(keep))ids.delete(key(gone.words,gone.helpers));
  return list.includes(one);
};
for(const file of [...seeds,log].filter(existsSync))for(const line of readFileSync(file,'utf8').split('\n'))if(line.endsWith('}')){
  const one=JSON.parse(line),helpers=one.helpers??0;
  if(one.cycle===cycle&&one.words[0].replaceAll('0','').length===moves&&one.words.length<=most&&existsSync(one.flyer))add({...one,helpers,score:score(one.loads,helpers)});
}
const build=(words,helpers,steps,from)=>new Promise(done=>{
  const id=`${process.pid}_${number++}`,timing=`${save}/${id}.txt`,flyer=`${save}/${id}.flyer`,count=words.length-helpers;
  writeFileSync(timing,(helpers?words.slice(0,count).map((_,s)=>`extra ${s} ${free}\n`).join(''):'')+freeText(words.map(word=>Uint8Array.from(word,Number))));
  const child=spawn(exe,['build','--timing',timing,'--steps',String(steps),'--seed',String(1+random(1e6)),'-o',flyer,...from?['--from',from]:[]]);let got='';
  child.stdout.on('data',part=>{got+=part;});child.on('close',()=>{
    rmSync(timing);built++;const found=got.match(/loads \[(.*?)\], flies/);
    if(!found){if(existsSync(flyer))rmSync(flyer);return done(null);}
    const loads=found[1].split(', ').map(Number),one={words,cycle,helpers,loads,score:score(loads,helpers),flyer};
    if(add(one))appendFileSync(log,JSON.stringify(one)+'\n');else rmSync(flyer);
    if(!helpers&&one.score<record){record=one.score;console.log(`PL ${Math.max(...loads)} [${loads.toSorted((a,b)=>b-a)}] ${flyer}  (${built} built)`);}
    done(one);
  });
});
while(Date.now()<end){
  const sizes=[...pools.keys()].filter(n=>pool(n).length),pick=list=>list[Math.floor(list.length*Math.random()**2)];
  const what=random(10);
  if(!sizes.length||what===0){ // a new core
    const n=2+random(3);await build(Array.from({length:n+2},word),2,steps/4);continue;
  }
  const one=pick(pool(sizes[random(sizes.length)])),n=one.words.length;
  if(what<=4&&n<most){const more=1+random(2);await build([...one.words,...Array.from({length:more},word)],more,steps,one.flyer);} // the helpers count, new ones in front
  else if(what<=6){const words=[...one.words];words[n-1-random(one.helpers||n)]=word();await build(words,one.helpers,steps,one.flyer);}
  else if(what===7){const words=[...one.words];words[random(n-one.helpers||n)]=word();await build(words,one.helpers,steps,one.flyer);}
  else if(what===8)await build(one.words,one.helpers,steps*2,one.flyer);
  else await build(one.words,0,steps*2,one.flyer);
  if(built%200===0)console.log(`${built} built; best per size of the part that counts: ${[...pools].filter(p=>p[0]>0).sort((a,b)=>a[0]-b[0]).map(([n,list])=>`${n}:${Math.max(...list[0].loads.slice(0,n))}/${list[0].score.toFixed(1)}`).join(' ')}`);
}
console.log(`${built} built`);for(const [n,list] of pools)if(n<0)console.log(`${-n} segments: PL ${Math.max(...list[0].loads)} [${list[0].loads.toSorted((a,b)=>b-a)}] ${list[0].flyer}`);
