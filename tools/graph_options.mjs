// All arrows that can exist between segments with given words: input of tools/graph_search.py.
//   node tools/graph_options.mjs MOVES CYCLE RESTS [even]  -> JSON on stdout. RESTS: most rests per cycle of a word
//   (1 = all moves in a row). even: only words that move on even ticks.
import {wordsOf,ways,sources,counts} from '../viewer/graph/timing.js';
const [m,C,rests=1]=process.argv.slice(2,5).map(Number),even=process.argv[5]==='even';
const words=wordsOf(C,m,4000).filter(w=>[...w.keys()].filter(t=>w[t]&&!w[(t+2)%C]).length<=rests&&!(even&&w.some((v,t)=>v&&t%2))),seg=words.map(word=>({word,sum:counts(word)}));
const made=(i,t)=>Math.floor(t/C)*m+seg[i].sum[t%C],options=[];
for(let y=0;y<words.length;y++)for(let t=0;t<C;t++)if(words[y][t])for(const kind of ['push','pull'])for(let x=0;x<words.length;x++)for(const way of ways(seg[x],seg[y],t,kind)){
  const e=way.e+C,before=s=>s+C*(s<way.e),held=Math.max(...way.byX.map(before)),rode=way.moves.filter(s=>before(s)>=held).length;
  const ahead=(kind==='push'?1-made(y,e):-2-made(y,e+2))+rode+made(x,held);
  const power=[];for(let z=0;z<words.length;z++)for(const s of sources(way,[seg[x],seg[y],seg[z]],1))if(s.z===2)power.push({z,races:s.races,ahead:(kind==='push'?made(y,e)-1:made(y,e+2)+2)-made(z,e)});
  const own=sources(way,[seg[x],seg[y]],1).find(s=>s.onY&&s.type==='block');
  options.push({x,y,t,kind,ahead,byX:way.byX,byY:way.byY,own:own?own.races:null,power:[...new Map(power.filter(p=>!p.races.length).map(({z,ahead})=>[z,{z,ahead}])).values()]});
}
console.log(JSON.stringify({m,C,words:words.map(w=>[...w].map(v=>v?'m':'.').join('')),options}));
