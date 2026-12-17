// Looks for light flyers by changing words: how many segments there are and when each of them moves. The constructor
// picks the arrows (graph_build.mjs --free). Good sets of words are built again with more steps and other numbers.
//   node tools/word_evolve.mjs MOVES CYCLE LOG [--segments 6-14] [--minutes 5] [--steps 60000] [--any] [--save DIR] [--start FLYER] [--turn T]
// Only words that start all moves at even ticks, unless --any. --rows: only words that make all their moves right after each other, then rest: those
// give the lightest flyers from 3 bps on. LOG: lines of JSON {words, cycle, loads, steps, flyer}.
// --every: first builds every set of words once (up to a turn of the clock), the smallest sets first; for a few segments that is quick, as most sets cannot fly.
// --turn T: every word comes with itself T ticks later, 2T ticks later and so on, for flyers that turn or mirror into themselves.
// Most builds go on from the flyer of one of the best sets, with one to three of its words changed. --start: a flyer to begin with. --steps: the longest build.
import {spawn,execFileSync} from 'node:child_process';
import {readFileSync,appendFileSync,existsSync,mkdirSync,writeFileSync,rmSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {wordsOf} from '../viewer/graph/timing.js';
import {freeText} from '../viewer/graph/plan.js';

const tool=process.env.GC??fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url));
const args=process.argv.slice(2),option=(name,other)=>{const at=args.indexOf(name);return at<0?other:args.splice(at,2)[1];},flag=name=>{const at=args.indexOf(name);if(at>=0)args.splice(at,1);return at>=0;};
const [least,most]=option('--segments','6-14').split('-').map(Number),end=Date.now()+60000*Number(option('--minutes',5)),full=Number(option('--steps',60000)),any=flag('--any'),rows=flag('--rows'),every=flag('--every'),save=option('--save','target/words'),start=option('--start'),by=Number(option('--turn',0));
const KEEP=150,[m,c,log]=args,moves=Number(m),cycle=Number(c);mkdirSync(save,{recursive:true});
const all=wordsOf(cycle,moves).map(word=>word.join('')).filter(word=>any||[...word].every((on,t)=>on==='0'||t%2===0)).filter(word=>!rows||[...word].filter((on,t)=>on==='1'&&word[(t+2)%cycle]==='0').length===1);
const turn=(word,r)=>word.slice(r)+word.slice(0,r);
/** The words that come with this one: itself T, 2T.. ticks later. */
const orbit=word=>by?[...new Set(Array.from({length:cycle},(_,k)=>turn(word,k*by%cycle)))]:[word];
/** One word of each orbit, or nothing if they are not whole orbits. */
const first=words=>{const left=[...words],found=[];while(left.length){found.push(left[0]);for(const word of orbit(left[0])){const at=left.indexOf(word);if(at<0)return null;left.splice(at,1);}}return found;};
/** The same for the same words in another order or at another time. */
const key=words=>Array.from({length:words[0].length},(_,r)=>words.map(word=>turn(word,r)).sort().join()).sort()[0];
/** Compares two lists of loads, the heaviest first: negative if a is lighter. */
const order=(a,b)=>{for(let i=0;i<a.length&&i<b.length;i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length;};
const random=n=>Math.floor(Math.random()*n),pool=new Map();
const add=one=>{const id=key(one.words),old=pool.get(id);if(!old||order(one.loads,old.loads)<0)pool.set(id,{...one,tried:(old?.tried??0)+1});else old.tried++;};
const best=()=>[...pool.values()].sort((a,b)=>order(a.loads,b.loads));
if(existsSync(log)){
  // The log only keeps the best of every speed. A line that another run is writing now may be missing its end.
  const lines=readFileSync(log,'utf8').split('\n').filter(line=>line.endsWith('}')),all=lines.map(line=>JSON.parse(line)),speed=one=>`${one.words[0].replaceAll('0','').length}/${one.cycle}`;
  const seen=new Map(),keep=all.sort((a,b)=>order(a.loads,b.loads)).filter(one=>{const id=speed(one)+key(one.words);if(seen.has(id))return false;seen.set(id,1);const n=(seen.get(speed(one))??0)+1;seen.set(speed(one),n);return n<=KEEP;});
  writeFileSync(log,keep.map(one=>JSON.stringify(one)+'\n').join(''));
  for(const one of keep)if(speed(one)===`${moves}/${cycle}`&&one.words.length<=most&&one.words.length>=least&&first(one.words))add(one);
}
/** The words of a flyer, in the order and at the ticks that the constructor sees. */
const wordsIn=flyer=>{try{return [...execFileSync(tool,['timing',flyer],{encoding:'utf8',maxBuffer:1e8}).matchAll(/word ([01]+)/g)].map(found=>found[1]);}catch{return null;}};
if(start){
  const loads=JSON.parse(execFileSync(tool,['timing',start],{encoding:'utf8',maxBuffer:1e8}).split('\n')[0].slice(6));
  add({words:wordsIn(start),cycle,loads:loads.sort((a,b)=>b-a),steps:full/4,flyer:start});
}
/** Every set of words of the allowed sizes, once. */
const queue=[];
if(every){const seen=new Set(),more=(from,words,size)=>{if(words.length===size){const id=key(words);if(!seen.has(id)&&!pool.has(id)){seen.add(id);queue.push(words);}}else for(let i=from;i<all.length;i++)more(i,[...words,all[i]],size);};for(let size=least;size<=most;size++)more(0,[],size);console.log(`${queue.length} sets of words`);}
let number=0,built=0;
const build=(words,steps,from)=>new Promise(done=>{
  const id=`${process.pid}_${number++}`,timing=`${save}/${id}.txt`,flyer=`${save}/${id}.flyer`;writeFileSync(timing,freeText(words.map(word=>Uint8Array.from(word,Number))));
  const child=spawn(tool,['build','--timing',timing,'--steps',String(steps),'--seed',String(1+random(1e6)),'-o',flyer,...from?['--from',from]:[]]);let got='';
  child.stdout.on('data',part=>{got+=part;});child.on('close',()=>{
    rmSync(timing);built++;const found=got.match(/loads \[(.*?)\], flies/);
    if(!found)return done();
    const one={words,cycle,loads:found[1].split(', ').map(Number).sort((a,b)=>b-a),steps,flyer},record=best()[0];add(one);
    appendFileSync(log,JSON.stringify(one)+'\n');
    if(!record||order(one.loads,record.loads)<0)console.log(`PL ${one.loads[0]} [${one.loads}] ${flyer}  ${words.join(' ')}   (${built} built)`);
    done();
  });
});
await Promise.all([0,1].map(async()=>{
  while(Date.now()<end){
    if(queue.length){await build(queue.shift(),full/4);continue;}
    const list=best(),one=list[Math.min(list.length-1,Math.floor(-Math.log(1-Math.random())*4))],size=()=>words.reduce((sum,word)=>sum+orbit(word).length,0);
    const from=one&&random(8)&&existsSync(one.flyer)?one.flyer:null,theirs=from&&wordsIn(from);let words;
    if(theirs&&random(4)===0){one.tried++;await build(theirs,Math.min(full,one.steps*2),from);continue;} // the same, longer
    if(theirs)words=first(theirs)??first(one.words);
    else{words=[];const want=least+random(most-least+1);while(size()<want)words.push(all[random(all.length)]);}
    for(let k=from?1+random(3):0;k>0;k--){
      const what=random(4),at=random(words.length);
      if(what===0)words.push(all[random(all.length)]);
      else if(what===1)words.splice(at,1);
      else words[at]=all[random(all.length)];
    }
    if(size()<least||size()>most)continue;
    words=words.flatMap(orbit);if(!pool.has(key(words)))await build(words,full/4,from);
  }
}));
console.log(`${built} built`);for(const one of best().slice(0,5))console.log(`PL ${one.loads[0]} [${one.loads}] ${one.flyer}  ${one.words.join(' ')}`);
