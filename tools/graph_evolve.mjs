// Looks for light flyers by changing graphs: takes a good graph, gives one or two moves to another segment or turns a
// push into a pull, builds the result and keeps the best. Every graph is judged by the flyer, not by the estimate.
//   node tools/graph_evolve.mjs MOVES CYCLE LOG [--segments 3-6] [--minutes 5] [--slack 2] [--from LOG] [--save DIR] ["A>B 3 B<A 1 ..."]
// LOG: lines of JSON {name, arrows, cycle, estimate, built, loads}; graphs in it are not built again, and the best are parents.
// --from: first builds the 40 best graphs of another log again (of an older constructor, or other numbers of segments).
// --slack: skips graphs whose estimate is more than this above the best build.
import {Worker,isMainThread,parentPort} from 'node:worker_threads';
import {execFileSync} from 'node:child_process';
import {readFileSync,appendFileSync,existsSync,mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {estimate} from '../viewer/graph/estimate.js';
import {shape,names} from './graph_build.mjs';
import {timingText} from '../viewer/graph/plan.js';

const tool=fileURLToPath(new URL('../target/release/graph-construct'+(process.platform==='win32'?'.exe':''),import.meta.url));
const build=(text,steps,out)=>{
  const got=execFileSync(tool,['build',...steps?['--steps',String(steps)]:[],...out?['-o',out]:[]],{input:text,encoding:'utf8'}),found=got.match(/loads \[(.*?)\], flies/);
  return found?found[1].split(', ').map(Number).sort((a,b)=>b-a):null;
};
if(!isMainThread)parentPort.on('message',({into,moves,cycle,most,good,out})=>{
  // into[y]: the moves of y, each [source, 'push' or 'pull'].
  const arrows=toArrows(into),{pl,timing}=estimate(into.length,arrows,moves,cycle,{steps:20000}),done=(loads,note)=>parentPort.postMessage({into,estimate:pl===null?null:Math.round(pl),loads,note});
  if(!timing.words||pl>most)return done(null,timing.words?'estimate':'timing');
  let text;try{text=timingText(timing,arrows);}catch{return done(null,'timing');}
  let loads=build(text,4000);
  if(loads&&loads[0]<=good+1)loads=build(text,0,out)??loads;
  done(loads,loads?'':'no build');
});
function toArrows(into){
  const count=new Map();
  into.forEach((list,dst)=>list.forEach(([src,kind])=>{const id=`${src} ${dst} ${kind}`;count.set(id,(count.get(id)??0)+1);}));
  return [...count].map(([id,moves])=>{const [src,dst,kind]=id.split(' ');return {src:Number(src),dst:Number(dst),kind,moves};});
}
const toText=arrows=>arrows.map(a=>`${names[a.src]}${a.kind==='push'?'>':'<'}${names[a.dst]} ${a.moves}`);
const fromText=list=>{
  const all=[...new Set(list.flatMap(a=>[a[0],a[2]]))].sort(),into=all.map(()=>[]);
  for(const a of list)for(let k=0;k<Number(a.slice(4));k++)into[all.indexOf(a[2])].push([all.indexOf(a[0]),a[1]==='>'?'push':'pull']);
  return into;
};

if(isMainThread){
  const args=process.argv.slice(2),option=(name,other)=>{const at=args.indexOf(name);return at<0?other:args.splice(at,2)[1];};
  const [least,most]=option('--segments','3-6').split('-').map(Number),end=Date.now()+60000*Number(option('--minutes',5)),slack=Number(option('--slack',2)),save=option('--save','target/evolve'),from=option('--from');
  const [m,c,log,...start]=args,moves=Number(m),cycle=Number(c);mkdirSync(save,{recursive:true});
  const key=into=>shape(into.length,toArrows(into).map(a=>[a.src,a.kind==='push'?'>':'<',a.dst,a.moves]));
  const energy=loads=>loads.reduce((sum,load)=>sum+2**load,0)/loads.length+2**loads[0];
  const seen=new Map(),pool=[],random=n=>Math.floor(Math.random()*n);
  const add=(into,loads)=>{if(loads)pool.push({into,loads,energy:energy(loads)});pool.sort((a,b)=>a.energy-b.energy);};
  /** Graphs of a log with their loads. */
  const logged=file=>existsSync(file)?readFileSync(file,'utf8').trim().split('\n').filter(Boolean).map(line=>JSON.parse(line)).filter(one=>one.cycle===cycle)
    .map(one=>({into:fromText(one.arrows),loads:one.loads??one.built?.match(/loads \[(.*)\]/)?.[1].split(', ').map(Number).sort((a,b)=>b-a)}))
    .filter(({into})=>into.length<=most&&into.every(list=>list.length===moves)):[];
  for(const {into,loads} of logged(log)){seen.set(key(into),true);add(into,loads);}
  const old=from?logged(from).filter(one=>one.loads).sort((a,b)=>energy(a.loads)-energy(b.loads)).slice(0,40).map(one=>one.into):[];
  const todo=[...start.map(text=>fromText(text.match(/\w[<>]\w \d+/g))),...old];
  const change=()=>{
    if(!pool.length)return null;
    const parent=pool[Math.min(pool.length-1,Math.floor(-Math.log(1-Math.random())*6))],into=parent.into.map(list=>list.map(move=>[...move]));
    for(let k=1+random(3);k>0;k--){
      const n=into.length,what=random(10),y=random(n),move=into[y][random(moves)];
      if(what===0&&n<most){ // a copy of a segment, that takes over some of what the first one brings
        into.push(into[y].map(one=>[...one]));
        for(const list of into)for(const one of list)if(one[0]===y&&random(2))one[0]=n;
      }else if(what===1&&n>least){ // a segment less; others bring its pistons
        into.splice(y,1);
        into.forEach((list,at)=>{for(const one of list){if(one[0]===y)one[0]=y+1+random(n-1);if(one[0]>y)one[0]--;one[0]%=n-1;if(one[0]===at)one[0]=(at+1)%(n-1);}});
      }else if(what<4)move[1]=move[1]==='push'?'pull':'push';
      else if(what<5){const other=into[random(n)][random(moves)];[move[0],other[0]]=[other[0],move[0]];}
      else move[0]=random(n);
      into.forEach((list,at)=>{for(const one of list)if(one[0]===at)one[0]=(at+1+random(into.length-1))%into.length;});
    }
    return into;
  };
  // Every segment must bring a piston; else it is dead weight.
  const fine=into=>into.every((_,x)=>into.some(list=>list.some(([src])=>src===x)));
  const count={looked:0,built:0};let number=0;
  const next=()=>{
    for(let tries=0;tries<2000;tries++){const into=todo.shift()??change();if(!into)return null;const id=key(into);if(seen.has(id)||!fine(into))continue;seen.set(id,true);return into;}
    return null;
  };
  await Promise.all(Array.from({length:4},(_,i)=>new Promise(done=>{
    const worker=new Worker(fileURLToPath(import.meta.url));
    const go=()=>{
      const into=Date.now()<end?next():null;if(!into)return worker.terminate().then(done);
      const good=pool[0]?.loads[0]??99;worker.postMessage({into,moves,cycle,most:good+slack,good,out:`${save}/${process.pid}_${number++}_${i}.flyer`});
    };
    worker.on('message',({into,estimate,loads})=>{
      count.looked++;
      if(loads){
        count.built++;const best=pool[0]?.energy??Infinity;add(into,loads);
        const arrows=toText(toArrows(into));
        appendFileSync(log,JSON.stringify({name:`evolved_${into.length}`,arrows,cycle,estimate,built:`PL ${loads[0]}`,loads})+'\n');
        if(energy(loads)<best)console.log(`PL ${loads[0]} [${loads}] est ${estimate}  ${arrows.join('  ')}   (${count.looked} looked at, ${count.built} built)`);
      }
      go();
    });go();
  })));
  console.log(`${count.looked} graphs, ${count.built} built, best PL ${pool[0]?.loads[0]}`);
}
