import {readFileSync,readdirSync} from 'node:fs'; import {recorder} from '../../../viewer/graph/cycle.js'; import {bringers} from '../../../viewer/graph/estimate.js';
const engine=(await WebAssembly.instantiate(readFileSync('dist/fastflyer.wasm'),{})).instance.exports,copy=(p,n)=>new Uint8Array(engine.memory.buffer,p,n).slice();
const want=['1>0 2','1>2 1','2>3 2','3<2 1','3>4 2','2<1 1','0<1 1'],perms=(a)=>a.length<2?[a]:a.flatMap((x,i)=>perms([...a.slice(0,i),...a.slice(i+1)]).map(r=>[x,...r]));const P=perms([0,1,2,3,4]),L=[];
for(const f of readdirSync('target/big/q').filter(f=>/^w_.*flyer$/.test(f))){
  let bytes=new Uint8Array(readFileSync('target/big/q/'+f));const r=recorder(bytes);
  for(let t=1;t<=600;t++){const p=engine.ff_alloc(bytes.length);new Uint8Array(engine.memory.buffer,p,bytes.length).set(bytes);if(!engine.ff_run(p,bytes.length,t,1,0))break;engine.ff_free(p,bytes.length);
    const shift=['x','y','z'].map(a=>Number(engine[`ff_shift_${a}`]()));bytes=copy(engine.ff_flyer_ptr(),engine.ff_flyer_len());r.record(bytes,shift);}
  const g=r.graph(),nodes=g.nodes.map((n,i)=>i).filter(i=>g.nodes[i].moves),often=8/g.cycle,E=[];
  for(const e of g.edges)for(const from of [bringers(g.dots,e.src)])E.push({from,dst:e.dst,k:e.kind==='push'?'>':'<',n:e.moves*often});
  const ok=nodes.length===5&&P.some(p=>{const m=new Map(nodes.map((n,i)=>[n,p[i]])),left=new Map(want.map(w=>[w.slice(0,3),+w.slice(4)]));
    const go=(i)=>{if(i===E.length)return [...left.values()].every(v=>Math.abs(v)<.05);const e=E[i];return e.from.some(s=>{const k=`${m.get(s)}${e.k}${m.get(e.dst)}`;if((left.get(k)??0)<e.n-.05)return false;left.set(k,left.get(k)-e.n);const r=go(i+1);left.set(k,left.get(k)+e.n);return r;});};return go(0);});
  const l=g.nodes.map(n=>n.load).filter((_,i)=>nodes.includes(i)).sort((a,b)=>b-a);L.push([l[0],l.reduce((s,x)=>s+(x===l[0]),0),l.join(' '),ok,f]);}
L.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);const yes=L.filter(x=>x[3]);console.log(L.length,'flyers,',yes.length,'have exactly the graph');for(const x of L.slice(0,8))console.log('all ',x.slice(2).join(' | '));for(const x of yes.slice(0,8))console.log('same',x.slice(2).join(' | '));
