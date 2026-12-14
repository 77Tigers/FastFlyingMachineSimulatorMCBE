// Does the timing model (viewer/graph/timing.js) know every real piston of the bank? Real words and real carriers in;
// asks for a way to make each move and for the real power source. node flyers/WIP/experiments/pl_from_graph_20261214/check_ticks.mjs [-v]
import {readFileSync} from 'node:fs';
import {counts,ways,sources} from '../../../../viewer/graph/timing.js';
const F=JSON.parse(readFileSync('target/pl_ticks.json')),verbose=process.argv.includes('-v');
const all={};let total=0,okWay=0,okPower=0,steady=0;const bad={},began=performance.now();
for(const f of F){
  const C=f.cycle;
  const seg=f.bodies.map(b=>{const word=new Uint8Array(C);for(const t of b.starts)if(t>=C&&t<2*C)word[t%C]=1;return {word,sum:counts(word)};});
  const m=seg[0].sum[C];if(seg.some(s=>s.sum[C]!==m)){console.log('uneven',f.file);continue;}
  const cache=new Map();let n=0,w=0,pw=0;const why={};
  const own=new Map(f.other.map(o=>{const c=new Map();for(const [,bs] of o.rides)for(const b of bs)c.set(b,(c.get(b)||0)+1);
    return [o.id,[...c].filter(([,k])=>k>=.95*o.rides.length).map(([b])=>b)];}));
  for(const p of f.pistons)for(const [i,a] of p.acts.entries()){
    // Random order can make a piston fire earlier or later than last time: only whole rounds count.
    const gap=i?a.act-p.acts[i-1].act:1,rounds=gap/C;if(a.ext===null||gap%C)continue;
    const N=gap,prev=p.rides.filter(([t])=>t>=a.ext-N&&t<a.ext);
    for(const Y of a.hit){
      const other=prev.filter(([,b])=>!b.includes(Y));const X=other.length?other.at(-1)[1]:[Y];
      n++;total++;
      const t=a.act%N,kind=a.pull?'pull':'push';let got=[];
      for(const x of X){const id=`${x},${Y},${t},${kind},${rounds}`;if(!cache.has(id))cache.set(id,ways(seg[x],seg[Y],t,kind,rounds,m<=4));got=got.concat(cache.get(id));}
      const real=prev.map(([t])=>t%N).sort((a,b)=>a-b).join();
      const same=got.filter(g=>[...g.moves].sort((a,b)=>a-b).join()===real);
      if(same.length){w++;okWay++;}else{const k=kind+rounds+' '+prev.map(([,b])=>b.includes(Y)?'y':X.includes(b[0])?'X':'z').join('')+(got.length?' other way':' no way');why[k]=(why[k]||0)+1;(all[k]??=[0,f.file])[0]++;continue;}
      const s=a.src[0],zs=s?own.get(s.id)??[]:[];
      const src=same.flatMap(g=>sources(g,seg,Y)).filter(q=>zs.includes(q.z)&&(q.type==='block')===(s.kind!==7));
      if(src.length){pw++;okPower++;}else{const k=`power ${kind} ${s?{6:'RB',7:'ob',8:'rod'}[s.kind]:'?'} ${zs.includes(Y)?'Y':zs.some(z=>X.includes(z))?'X':zs.length?'other':'hop'}`;why[k]=(why[k]||0)+1;(all[k]??=[0,f.file])[0]++;}
    }
  }
  if(w<n||pw<n){bad[f.file]=1;if(verbose)console.log(f.file.padEnd(44),`C${C} m${m} pistons ${n} way ${w} power ${pw}`,JSON.stringify(why));}
}
console.log(Object.entries(all).sort((a,b)=>b[1][0]-a[1][0]).slice(0,30).map(([k,v])=>k+'  '+v.join(' ')).join('\n'));
console.log(`${total} firings: way found ${okWay}, and the real power source allowed ${okPower}; flyers with a miss ${Object.keys(bad).length} of ${F.length}; ${((performance.now()-began)/1000).toFixed(1)} s`);
