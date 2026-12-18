// Scores the guesses of numbers_test.mjs: for every built change, how far each way of guessing was from the loads of the built flyer.
// node flyers/WIP/experiments/one_page_20261217/numbers_score.mjs [target/numbers_test/results.jsonl]
import {readFileSync} from 'node:fs';
const rows=readFileSync(process.argv[2]??'target/numbers_test/results.jsonl','utf8').trim().split('\n').map(JSON.parse).filter(r=>r.built?.flies);
const R=Math.round;
const ways={
  'estimate alone':r=>r.after.map(R),
  'real + change, every segment':r=>r.after.map((v,i)=>Math.max(1,r.real[i]+R(v)-R(r.before[i]))),
  'real + change at the ends only':r=>r.after.map((v,i)=>i===r.src||i===r.dst?Math.max(1,r.real[i]+R(v)-R(r.before[i])):r.real[i]),
  'real + change where the word changed':r=>r.after.map((v,i)=>r.afterWords[i]!==r.beforeWords?.[i]||i===r.src||i===r.dst?Math.max(1,r.real[i]+R(v)-R(r.before[i])):r.real[i]),
  'real, unchanged':r=>r.real,
  'lower of real + change and estimate':r=>r.after.map((v,i)=>Math.min(R(v),Math.max(1,r.real[i]+R(v)-R(r.before[i])))),
  'lower of real + change and estimate + 1':r=>r.after.map((v,i)=>Math.min(R(v)+1,Math.max(1,r.real[i]+R(v)-R(r.before[i])))),
  'lower of real + change and estimate + 2':r=>r.after.map((v,i)=>Math.min(R(v)+2,Math.max(1,r.real[i]+R(v)-R(r.before[i])))),
  'estimate if the flyer is heavier':r=>Math.max(...r.real)>Math.max(...r.before.map(R))+1?r.after.map(R):r.after.map((v,i)=>Math.max(1,r.real[i]+R(v)-R(r.before[i]))),
};
const score=(rows,title)=>{
console.log(`\n${rows.length} ${title}`);
for(const [name,guess] of Object.entries(ways)){
  let abs=0,n=0,plAbs=0,plBias=0,far=0,farN=0,near=0,nearN=0;
  for(const r of rows){
    const g=guess(r),b=r.built.loads;
    g.forEach((v,i)=>{const e=Math.abs(v-b[i]);abs+=e;n++;if(i===r.src||i===r.dst){near+=e;nearN++;}else{far+=e;farN++;}});
    const pl=Math.max(...g);plAbs+=Math.abs(pl-r.built.pl);plBias+=pl-r.built.pl;
  }
  console.log(name.padEnd(40),`segment error ${(abs/n).toFixed(2)} (ends ${(near/nearN).toFixed(2)}, others ${(far/farN).toFixed(2)})  PL error ${(plAbs/rows.length).toFixed(2)}, bias ${(plBias/rows.length).toFixed(2)}`);
}};
const plOf=list=>Math.max(...list.map(R));
score(rows,'built changes that fly');
score(rows.filter(r=>plOf(r.real)>plOf(r.before)+1),'of flyers heavier than the estimate of their graph');
score(rows.filter(r=>plOf(r.real)<=plOf(r.before)+1),'of the other flyers');
const real=rows.map(r=>r.built.pl-Math.max(...r.real));
console.log('\nbuilt PL minus the PL before the change:',Object.entries(real.reduce((m,v)=>(m[v]=(m[v]||0)+1,m),{})).sort((a,b)=>a[0]-b[0]).map(([k,v])=>`${k}:${v}`).join(' '));
