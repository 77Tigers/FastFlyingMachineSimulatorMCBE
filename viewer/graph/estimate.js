// Estimates the push limit a carry graph needs, from the graph alone. The same model
// as tools/graph_pl.py, where it is explained, with a solver quick enough to run on
// every change. Arrows are {src,dst,kind,moves} with node numbers.

// Load of a segment, per move it makes: FLAT, and LONG if it is longer than 1. Then
// BLOCK for every extra block of length, and the pistons it carries.
const BEST=[2,1,0],TYPICAL=[2,.97,.66],MAX_EXTRA=20;

/** A pushed segment sits `step` ahead of the one that brought the piston, a pulled one
 * as far behind. `frac` is where each segment is within a block; `open` are the arrows
 * on loops whose steps do not add up to whole blocks. */
function places(count,arrows,step){
  const near=Array.from({length:count},()=>[]),frac=Array(count).fill(null),up=Array(count).fill(null),depth=Array(count).fill(0);
  arrows.forEach((arrow,i)=>{
    const ahead=arrow.kind==='push'?step:-step;
    near[arrow.src].push([arrow.dst,ahead,i]);near[arrow.dst].push([arrow.src,-ahead,i]);
  });
  const wrap=value=>((value%1)+1)%1;
  for(let root=0;root<count;root++){
    if(frac[root]!==null)continue;
    frac[root]=0;
    const queue=[root];
    for(const from of queue)for(const [to,ahead,i] of near[from])if(frac[to]===null){
      frac[to]=wrap(frac[from]+ahead);up[to]=[from,i];depth[to]=depth[from]+1;queue.push(to);
    }
  }
  const loose=arrows.map(({src,dst,kind})=>{
    const gap=wrap(frac[src]+(kind==='push'?step:-step)-frac[dst]);return Math.min(gap,1-gap)>1e-6;
  });
  const open=new Set();
  arrows.forEach(({src,dst},i)=>{
    if(!loose[i])return;
    open.add(i);
    for(let a=src,b=dst;a!==b;){
      if(depth[a]<depth[b])[a,b]=[b,a];
      open.add(up[a][1]);a=up[a][0];
    }
  });
  return {frac,loose,open};
}

/** Positions that keep every limit [a,b,w], "b is at most w past a", or null. From
 * node `source` if given: then how far past it each node can be. */
function settle(size,limits,source){
  const at=Array(size).fill(source===undefined?0:Infinity);
  if(source!==undefined)at[source]=0;
  for(let round=0;round<=size;round++){
    let changed=false;
    for(const [a,b,w] of limits)if(at[a]+w<at[b]){at[b]=at[a]+w;changed=true;}
    if(!changed)return at;
  }
  return null;
}

function solve(count,arrows,moves,step,{frac,loose},[flat,long,block]){
  const carried=Array(count).fill(0);
  for(const arrow of arrows)carried[arrow.src]+=arrow.moves;
  const base=carried.map(pistons=>flat*moves+Math.max(pistons,moves-1));
  // Segment i has its back end at node i and its front end at node count+i.
  const limits=[];
  arrows.forEach(({src,dst,kind},i)=>{
    const ahead=(kind==='push'?step:-step)-frac[dst]+frac[src],slack=loose[i]?.5:1e-6;
    limits.push([count+src,dst,Math.floor(ahead+slack)],[count+dst,src,Math.floor(slack-ahead)]);
  });
  const ends=base.map((_,i)=>[i,count+i,0]);
  for(let i=0;i<count;i++)limits.push(ends[i],[count+i,i,0]);
  const longest=room=>room<long*moves+block-1e-9?0:block?Math.min(MAX_EXTRA,Math.floor((room-long*moves)/block+1e-9)):MAX_EXTRA;
  const fits=load=>{
    for(let i=0;i<count;i++){
      if(load<base[i]-1e-9)return false;
      ends[i][2]=longest(load-base[i]);
    }
    return !!settle(2*count,limits);
  };
  const lengths=Array.from({length:MAX_EXTRA},(_,extra)=>long*moves+block*(extra+1));
  const loads=[...new Set([...base,...base.flatMap(value=>lengths.map(more=>value+more))])].sort((a,b)=>a-b);
  let low=0,high=loads.length-1;
  while(low<high){const middle=low+high>>1;if(fits(loads[middle]))high=middle;else low=middle+1;}
  if(!fits(loads[low]))return null;
  // Then make every segment as short as the others allow, the heaviest first.
  const extra=Array(count).fill(0);
  for(const i of base.map((_,i)=>i).sort((a,b)=>base[b]-base[a])){
    extra[i]=ends[i][2]&&Math.max(0,-settle(2*count,limits,count+i)[i]);ends[i][2]=extra[i];
  }
  return {extra,loads:base.map((value,i)=>value+(extra[i]?lengths[extra[i]-1]:0))};
}

/** `moves` of every segment in a cycle of `cycle` rt. Returns {best, typical}, each with
 * the `loads` and `extra` lengths of the segments (null: impossible), and the arrows on `open` loops. */
export function estimate(count,arrows,moves,cycle){
  const step=1+4*moves/cycle,at=places(count,arrows,step);
  const [best,typical]=[BEST,TYPICAL].map(weights=>solve(count,arrows,moves,step,at,weights));
  return {best,typical,open:at.open};
}

/** The fastest cycle that lets every segment rest for two slots (4 rt) in a row. */
export const usualCycle=moves=>2*(Math.ceil(moves-1e-6)+2);
