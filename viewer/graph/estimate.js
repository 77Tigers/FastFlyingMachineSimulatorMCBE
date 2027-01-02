// What the page itself has to know about a carry graph. The estimate of its push limit, and its timing, come from the constructor
// (tools/src/construct/estimate.rs): see `estimator` in constructor.js. Arrows are {src,dst,kind,moves} with node numbers.
// A dot is a node that is no segment: any of the segments with a line to it (an arrow of kind 'line', without moves) may bring the pistons of the arrows that come
// from it.
/** The number of dot k of a flyer, below those of all segments, and back. */
export const dotNumber=k=>-1-k;
/** The segments that may bring the pistons of a node, in a flyer with these dots. */
export const bringers=(dots,node)=>node<0?dots[dotNumber(node)]:[node];

/** The flyer that a graph is, or null without moves. Segments without any arrow are not in it, but parts with no arrow between them are: they can still power
 * each other. {nodes: the numbers of its segments in the graph, dots: per dot the segments with a line to it, arrows: numbered within the flyer, from: their
 * numbers in the graph, got: moves each segment gets per cycle, moves: what it should get: `wanted`, or else the most of those}. */
export function flyerOf(arrows,wanted=null){
  const lines=arrows.filter(({kind})=>kind==='line'),drawn=[...new Set(arrows.flatMap(({src,dst})=>[src,dst]))].sort((a,b)=>a-b);
  const places=[...new Set(lines.map(({dst})=>dst))].sort((a,b)=>a-b),nodes=drawn.filter(i=>!places.includes(i));
  const at=i=>places.includes(i)?dotNumber(places.indexOf(i)):nodes.indexOf(i),from=[...arrows.keys()].filter(i=>arrows[i].kind!=='line');
  const mine=from.map(i=>arrows[i]).map(({src,dst,kind,moves})=>({src:at(src),dst:at(dst),kind,moves}));
  const got=nodes.map((_,i)=>mine.reduce((all,{dst,moves})=>dst===i?all+moves:all,0));
  if(!got.some(moves=>moves))return null;
  return {nodes,dots:places.map(dot=>lines.filter(({dst})=>dst===dot).map(({src})=>at(src))),arrows:mine,from,got,moves:wanted??Math.max(...got)};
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
  const {nodes,dots,got}=flyerOf(arrows)??{},moves=Math.round(got?.[0]??0);
  return moves>0&&nodes.length+dots.length===count&&got.every(value=>Math.abs(value-moves)<1e-6)?moves:null;
}

/** The fastest cycle that lets every segment rest for two slots (4 rt) in a row. */
export const usualCycle=moves=>2*(Math.ceil(moves-1e-6)+2);
