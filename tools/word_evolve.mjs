// Looks for light flyers by changing words: how many segments there are and when each of them moves. The constructor
// picks the arrows (graph_build.mjs --free). Good sets of words are built again with more steps and other numbers.
//   node tools/word_evolve.mjs MOVES CYCLE LOG [--segments 6-14] [--minutes 5] [--steps 60000] [--any] [--save DIR] [--start TIMING] [--turn T]
// Only words that start all moves at even ticks, unless --any. LOG: lines of JSON {words, cycle, loads, steps, flyer}.
// --turn T: every word comes with itself T ticks later, 2T ticks later and so on, for flyers that turn or mirror into themselves.
// --start: a file with word lines (graph-construct timing FLYER), to begin with. --steps: the longest build.
import {spawn} from 'node:child_process';
import {readFileSync,appendFileSync,existsSync,mkdirSync,writeFileSync,rmSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {wordsOf} from '../viewer/graph/timing.js';
import {freeText} from '../viewer/graph/plan.js';

const tool=process.env.GC??fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url));
const args=process.argv.slice(2),option=(name,other)=>{const at=args.indexOf(name);return at<0?other:args.splice(at,2)[1];},flag=name=>{const at=args.indexOf(name);if(at>=0)args.splice(at,1);return at>=0;};
const [least,most]=option('--segments','6-14').split('-').map(Number),end=Date.now()+60000*Number(option('--minutes',5)),full=Number(option('--steps',60000)),any=flag('--any'),save=option('--save','target/words'),start=option('--start'),by=Number(option('--turn',0));
const [m,c,log]=args,moves=Number(m),cycle=Number(c);mkdirSync(save,{recursive:true});
const all=wordsOf(cycle,moves).map(word=>word.join('')).filter(word=>any||[...word].every((on,t)=>on==='0'||t%2===0));
const turn=(word,r)=>word.slice(r)+word.slice(0,r);
/** The words that come with this one: itself T, 2T.. ticks later. */
const orbit=word=>by?[...new Set(Array.from({length:cycle},(_,k)=>turn(word,k*by%cycle)))]:[word];
/** One word of each orbit, or nothing if they are not whole orbits. */
const first=words=>{const left=[...words],found=[];while(left.length){found.push(left[0]);for(const word of orbit(left[0])){const at=left.indexOf(word);if(at<0)return null;left.splice(at,1);}}return found;};
/** The same for the same words in another order or at another time. */
const key=words=>Array.from({length:cycle},(_,r)=>words.map(word=>turn(word,r)).sort().join()).sort()[0];
const energy=loads=>loads.reduce((sum,load)=>sum+1.6**load,0)+1.6**loads[0]*3;
const random=n=>Math.floor(Math.random()*n),pool=new Map();
const add=one=>{const id=key(one.words),old=pool.get(id);if(!old||energy(one.loads)<energy(old.loads))pool.set(id,{...one,tried:(old?.tried??0)+1});else old.tried++;};
if(existsSync(log))for(const line of readFileSync(log,'utf8').trim().split('\n').filter(Boolean)){const one=JSON.parse(line);if(one.cycle===cycle&&one.words[0].replaceAll('0','').length===moves&&one.words.length<=most&&one.words.length>=least&&first(one.words))add(one);}
const best=()=>[...pool.values()].sort((a,b)=>energy(a.loads)-energy(b.loads));
let number=0,built=0;
const build=(words,steps,from)=>new Promise(done=>{
  const id=`${process.pid}_${number++}`,timing=`${save}/${id}.txt`,flyer=`${save}/${id}.flyer`;writeFileSync(timing,freeText(words.map(word=>Uint8Array.from(word,Number))));
  const child=spawn(tool,['build','--timing',timing,'--steps',String(steps),'--seed',String(1+random(1e6)),'-o',flyer,...from?['--from',from]:[]]);let got='';
  child.stdout.on('data',part=>{got+=part;});child.on('close',()=>{
    rmSync(timing);built++;const found=got.match(/loads \[(.*?)\], flies/);
    if(!found)return done();
    const one={words,cycle,loads:found[1].split(', ').map(Number).sort((a,b)=>b-a),steps,flyer},record=best()[0];add(one);
    appendFileSync(log,JSON.stringify(one)+'\n');
    if(!record||energy(one.loads)<energy(record.loads))console.log(`PL ${one.loads[0]} [${one.loads}] ${flyer}  ${words.join(' ')}   (${built} built)`);
    done();
  });
});
const given=start?[...readFileSync(start,'utf8').matchAll(/word ([01]+)/g)].map(found=>found[1]):null;
if(given)await build(given,full/4);
await Promise.all([0,1].map(async()=>{
  while(Date.now()<end){
    const list=best(),pick=()=>list[Math.min(list.length-1,Math.floor(-Math.log(1-Math.random())*4))];
    if(list.length>5&&random(3)===0){
      // Longer, or on from where it was; not always the same ones.
      const one=list.slice(0,12).sort((a,b)=>a.tried-b.tried)[random(4)];one.tried++;
      await build(one.words,Math.min(full,one.steps*3),random(2)&&existsSync(one.flyer)?one.flyer:null);continue;
    }
    const size=()=>words.reduce((sum,word)=>sum+orbit(word).length,0),want=least+random(most-least+1);
    let words=list.length&&random(8)?first(pick().words):[];
    if(!words.length)while(size()<want)words.push(all[random(all.length)]);
    for(let k=1+random(3);k>0;k--){
      const what=random(4),at=random(words.length);
      if(what===0)words.push(all[random(all.length)]);
      else if(what===1)words.splice(at,1);
      else words[at]=all[random(all.length)];
    }
    if(size()<least||size()>most)continue;
    words=words.flatMap(orbit);if(!pool.has(key(words)))await build(words,full/8);
  }
}));
console.log(`${built} built`);for(const one of best().slice(0,5))console.log(`PL ${one.loads[0]} [${one.loads}] ${one.flyer}  ${one.words.join(' ')}`);
