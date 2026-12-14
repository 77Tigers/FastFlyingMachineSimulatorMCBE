// Segments of real flyers (or of graphs given as text) with the timing of every piston around them, for segment_puzzle.py.
//   node .../cases.mjs OUT.json                    every kind of segment in the bank, with the fewest blocks seen
//   node .../cases.mjs OUT.json CYCLE "A>B 3" ...  the segments of one graph
import {readFileSync,writeFileSync} from 'node:fs';
import {schedule} from '../../../../viewer/graph/timing.js';
const [out,cycle,...text]=process.argv.slice(2),found=new Map();
const plan=(n,E,m,C)=>{let r=schedule(n,E,m,C,{budget:2000});if(r.reason)r=schedule(n,E,m,C,{budget:2000,more:true});return r;};
const side=(i,E,key)=>E.filter(e=>e[key]===i).map(e=>(e.kind==='push'?'+':'-')+e.moves).sort().join(' ');
function add(name,n,E,m,C,info){
  const r=plan(n,E,m,C);if(r.reason||r.rounds>1)return console.log(name,r.reason??'hops over rounds');
  for(let i=0;i<n;i++){
    const key=`m${m} in ${side(i,E,'dst')} out ${side(i,E,'src')}`,word=w=>[...r.words[w]];
    const real=info?.(i)??null,old=found.get(key);
    if(old&&(!real||old.real.blocks<=real.blocks))continue;
    found.set(key,{key,m,C,word:word(i),real,flyer:name,
      in:r.picks.filter(p=>E[p.arrow].dst===i).map(({arrow,way,sources})=>({arrow,kind:way.kind,e:way.e,moves:way.moves,byS:way.byY,byO:way.byX,races:way.race,other:word(E[arrow].src),own:sources.some(s=>s.onY&&s.type==='block')})),
      out:r.picks.filter(p=>E[p.arrow].src===i).map(({arrow,way,sources})=>({arrow,kind:way.kind,e:way.e,moves:way.moves,byS:way.byX,byO:way.byY,races:way.race,other:word(E[arrow].dst)}))});
  }
}
if(cycle){
  const names=[],E=text.map(s=>{const [,a,k,b,c]=/(\w+)([<>])(\w+) (\d+)/.exec(s);for(const x of [a,b])if(!names.includes(x))names.push(x);return {src:names.indexOf(a),dst:names.indexOf(b),kind:k==='>'?'push':'pull',moves:+c};});
  const m=E.filter(e=>e.dst===E[0].dst).reduce((s,e)=>s+e.moves,0);add('graph',names.length,E,m,+cycle);
}else{
  const ticks=new Map(JSON.parse(readFileSync('target/pl_ticks.json')).map(f=>[f.file,f]));
  for(const f of JSON.parse(readFileSync('target/pl_facts.json'))){
    const m=f.nodes[0].moves,C=f.cycle;if(C-2*m<4||m>4||f.nodes.some(q=>q.moves!==m))continue;
    const E=f.edges.filter(e=>e.src!==e.dst).map(e=>({...e,moves:Math.abs(e.moves-Math.round(e.moves))<.02?Math.round(e.moves):e.moves}));
    const power=f.nodes.map(()=>0);
    for(const o of ticks.get(f.file).other){const c=new Map();for(const [,bs] of o.rides)for(const b of bs)c.set(b,(c.get(b)||0)+1);
      const own=[...c].filter(([,k])=>k>=.95*o.rides.length);if(own.length===1)power[own[0][0]]++;}
    add(f.file,f.nodes.length,E,m,C,i=>({blocks:f.nodes[i].cells+power[i],glue:f.nodes[i].cells,length:Math.round(f.nodes[i].hi[0]-f.nodes[i].lo[0]+1),load:f.nodes[i].load}));
  }
}
writeFileSync(out,JSON.stringify([...found.values()]));console.log(found.size,'kinds of segment');
