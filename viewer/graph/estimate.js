// What the page itself has to know about a carry graph. The estimate of its push limit, and its timing, come from the constructor
// (tools/src/construct/estimate.rs): see `estimator` in constructor.js. Arrows are {src,dst,kind,moves} with node numbers.
/** The separate flyers in a graph: parts with no arrow between them. Each is
 * {nodes: their numbers in the graph, arrows: numbered within the flyer, from: their numbers in
 * the graph, got: moves each segment gets per cycle, moves: the most of those}. */
export function flyersOf(count,arrows){
  const group=Array.from({length:count},(_,i)=>i),top=i=>group[i]===i?i:group[i]=top(group[i]);
  for(const {src,dst} of arrows){const a=top(src),b=top(dst);group[Math.max(a,b)]=Math.min(a,b);}
  const flyers=new Map(),at=[];
  group.forEach((_,i)=>{
    const key=top(i);if(!flyers.has(key))flyers.set(key,{nodes:[],arrows:[],from:[],got:[],moves:0});
    const flyer=flyers.get(key);at[i]=flyer.nodes.length;flyer.nodes.push(i);flyer.got.push(0);
  });
  arrows.forEach(({src,dst,kind,moves},i)=>{
    const flyer=flyers.get(top(src));
    flyer.arrows.push({src:at[src],dst:at[dst],kind,moves});flyer.from.push(i);flyer.got[at[dst]]+=moves;
  });
  for(const flyer of flyers.values())flyer.moves=Math.max(...flyer.got);
  return [...flyers.values()];
}

/** The fastest cycle that lets every segment rest for two slots (4 rt) in a row. */
export const usualCycle=moves=>2*(Math.ceil(moves-1e-6)+2);
