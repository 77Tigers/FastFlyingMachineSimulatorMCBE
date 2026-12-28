// What the page itself has to know about a carry graph. The estimate of its push limit, and its timing, come from the constructor
// (tools/src/construct/estimate.rs): see `estimator` in constructor.js. Arrows are {src,dst,kind,moves} with node numbers.
// A dot is a node that is no segment: any of the segments with a line to it (an arrow of kind 'line', without moves) may bring the pistons of the arrows that come
// from it.
/** The number of dot k of a flyer, below those of all segments, and back. */
export const dotNumber=k=>-1-k;
/** The segments that may bring the pistons of a node, in a flyer with these dots. */
export const bringers=(dots,node)=>node<0?dots[dotNumber(node)]:[node];

/** The separate flyers in a graph: parts with no arrow between them. Each is
 * {nodes: the numbers of its segments in the graph, dots: per dot the segments with a line to it, arrows: numbered within the flyer, from: their numbers in
 * the graph, got: moves each segment gets per cycle, moves: what it should get: `wanted`, or else the most of those}. */
export function flyersOf(count,arrows,wanted=null){
  const isDot=new Set(arrows.filter(({kind})=>kind==='line').map(({dst})=>dst));
  const group=Array.from({length:count},(_,i)=>i),top=i=>group[i]===i?i:group[i]=top(group[i]);
  for(const {src,dst} of arrows){const a=top(src),b=top(dst);group[Math.max(a,b)]=Math.min(a,b);}
  const flyers=new Map(),at=[];
  group.forEach((_,i)=>{
    const key=top(i);if(!flyers.has(key))flyers.set(key,{nodes:[],dots:[],arrows:[],from:[],got:[],moves:0});
    const flyer=flyers.get(key);
    if(isDot.has(i)){at[i]=dotNumber(flyer.dots.push([])-1);return;}
    at[i]=flyer.nodes.length;flyer.nodes.push(i);flyer.got.push(0);
  });
  arrows.forEach(({src,dst,kind,moves},i)=>{
    const flyer=flyers.get(top(src));
    if(kind==='line'){flyer.dots[dotNumber(at[dst])].push(at[src]);return;}
    flyer.arrows.push({src:at[src],dst:at[dst],kind,moves});flyer.from.push(i);flyer.got[at[dst]]+=moves;
  });
  for(const flyer of flyers.values())flyer.moves=wanted??Math.max(...flyer.got);
  return [...flyers.values()];
}

/** The arrows of such a flyer without the moves that are too many for a segment: they go from its biggest arrows. */
export function withinMoves({arrows,got,moves}){
  const list=arrows.map(arrow=>({...arrow}));
  got.forEach((all,at)=>{
    let extra=all-moves;
    for(const arrow of list.filter(({dst})=>dst===at).sort((a,b)=>b.moves-a.moves)){
      if(extra<=1e-6)break;
      const less=Math.min(extra,arrow.moves);arrow.moves-=less;extra-=less;
    }
  });
  return list;
}
/** The number of moves that all segments get, or null if they do not get the same whole number. */
export function evenMoves(count,arrows){
  const got=flyersOf(count,arrows).flatMap(flyer=>flyer.got),moves=Math.round(got[0]??0);
  return moves>0&&got.every(value=>Math.abs(value-moves)<1e-6)?moves:null;
}

/** The fastest cycle that lets every segment rest for two slots (4 rt) in a row. */
export const usualCycle=moves=>2*(Math.ceil(moves-1e-6)+2);
