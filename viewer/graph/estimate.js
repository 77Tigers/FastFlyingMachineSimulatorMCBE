// Estimates the push limit a carry graph needs, from the graph alone: no block positions.
// Arrows are {src,dst,kind,moves} with node numbers. How the rules were found and how well
// they fit the bank: flyers/WIP/experiments/pl_from_graph_20261214/NOTES.md.
import {schedule,riders,counts} from './timing.js?v=__GRAPH_HASH__';

const MAX_EXTRA=20,FREE=3,SHARE=2; // SHARE: pistons per power block, at best (the lightest builds of 21 of 22 graphs)

/** Glue and redstone of a flat segment that is pushed `p` and pulled `q` times per cycle. The
 * pushers stand in a row with redstone of the segment between them, so one block serves two.
 * A sticky piston takes the other side of the same glue. (Above 6 pushes a grid is lighter.)
 * A single pusher and sticky pistons can get their power from any segment: see estimate(). */
export const blocksOf=(p,q)=>({redstone:p>1?Math.ceil(p/2):0,glue:Math.max(2*p-1,q)});
/** What a segment weighs more with 0, 1, 2, ... blocks of extra length, when the far end holds `n` pistons. One block further
 * is one block, with room around it. More takes a bridge with places to hold them, or just the length if that is more. Glue
 * that holds a pusher (`hold`) is part of the bridge. */
const bridges=(n,hold)=>Array.from({length:MAX_EXTRA+1},(_,extra)=>extra<2?extra:Math.max(Math.ceil(n/2)+2,extra)-(hold?1:0));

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
  return {open,links:arrows.map(({src,dst,kind},i)=>({arrow:i,src,dst,ahead:(kind==='push'?step:-step)-frac[dst]+frac[src],slack:loose[i]?.5:1e-6}))};
}

/** Moves that segment i made before tick t. */
const mover=words=>{
  const C=words[0].length,sums=words.map(counts);
  return (i,t)=>Math.floor(t/C)*sums[i][C]+sums[i][t%C];
};
/** The same from a timing, exactly: how far the glue of Y that a piston acts on is past the
 * glue of X that held it, both taken back to tick 0. */
function reaches({words,rounds,picks},arrows){
  const C=words[0].length,N=rounds*C,made=mover(words),links=new Map();
  for(const {arrow,way,by} of picks){
    const {src,dst,kind}=arrows[arrow],e=way.e+N,before=t=>t+N*(t<way.e); // the ride before e
    const ahead=(z,ticks)=>{
      const held=Math.max(...ticks.map(before)),rode=way.moves.filter(t=>before(t)>=held).length;
      return (kind==='push'?1-made(dst,e):-2-made(dst,e+2+way.hold))+rode+made(z,held);
    };
    const id=`${arrow},${ahead(src,way.byX)}`;
    if(!links.has(id))links.set(id,{arrow,src,dst,kind,ahead:ahead(src,way.byX),slack:0,count:0});
    links.get(id).count++;
    // Other segments that carry it must reach it too.
    for(const {z,ticks} of by)links.set(`${arrow},${z},${way.t},${ticks}`,{arrow,src:z,dst,kind,ahead:ahead(z,ticks),slack:0,count:0});
  }
  return [...links.values()];
}

/** Positions that keep every limit [a,b,w], "b is at most w past a", or null. From
 * node `source` if given: then how far past it each node can be, and in `by` the limit that decides that. */
function settle(size,limits,source,by=[]){
  const at=Array(size).fill(source===undefined?0:Infinity);
  if(source!==undefined)at[source]=0;
  for(let round=0;round<=size;round++){
    let changed=false;
    for(const limit of limits){const [a,b,w]=limit;if(at[a]+w<at[b]){at[b]=at[a]+w;by[b]=limit;changed=true;}}
    if(!changed)return at;
  }
  return null;
}

/** The lightest segments whose ends are far enough apart. Segment i weighs base[i], and bridge[i][n] more if it is n blocks longer. */
function solve(count,links,base,bridge){
  // Segment i has its back end at node i and its front end at node count+i.
  const limits=[];
  for(const {arrow,src,dst,ahead,slack} of links)limits.push([count+src,dst,Math.floor(ahead+slack),arrow],[count+dst,src,Math.floor(slack-ahead),arrow]);
  const ends=base.map((_,i)=>[i,count+i,0]);
  for(let i=0;i<count;i++)limits.push(ends[i],[count+i,i,0]);
  const fits=load=>{
    for(let i=0;i<count;i++){
      ends[i][2]=bridge[i].findLastIndex(more=>base[i]+more<=load+1e-9);
      if(ends[i][2]<0)return false;
    }
    return !!settle(2*count,limits);
  };
  const loads=[...new Set(base.flatMap((value,i)=>bridge[i].map(more=>value+more)))].sort((a,b)=>a-b);
  let low=0,high=loads.length-1;
  while(low<high){const middle=low+high>>1;if(fits(loads[middle]))high=middle;else low=middle+1;}
  if(!fits(loads[low]))return null;
  // Then make every segment as short as the others allow, the heaviest first.
  const extra=Array(count).fill(0);
  for(const i of base.map((_,i)=>i).sort((a,b)=>base[b]-base[a])){
    extra[i]=ends[i][2]&&Math.max(0,-settle(2*count,limits,count+i)[i]);ends[i][2]=extra[i];
  }
  const at=settle(2*count,limits);
  // What makes a segment long: the arrows on the chain of limits that holds its back end that far behind its front end.
  const stretch=extra.map((n,i)=>{
    if(!n)return [];
    const by=[],arrows=new Set();settle(2*count,limits,count+i,by);
    for(let node=i,steps=0;node!==count+i&&by[node]&&steps<=2*count;node=by[node][0],steps++)if(by[node][3]!==undefined)arrows.add(by[node][3]);
    return [...arrows];
  });
  return {extra,stretch,back:at.slice(0,count),front:at.slice(count),loads:base.map((value,i)=>value+bridge[i][extra[i]])};
}

/** An order of the segments that depends on the shape of the graph only, not on how it was
 * numbered: the same graph gets the same estimate however it was drawn. Segments that
 * still look the same when their neighbours, and theirs, are compared are told apart one by one. */
function shapeOrder(count,arrows){
  const near=Array.from({length:count},()=>[]);
  for(const {src,dst,kind,moves} of arrows){near[src].push([`>${kind}${moves}:`,dst]);near[dst].push([`<${kind}${moves}:`,src]);}
  const refine=color=>{
    for(let kinds=new Set(color).size;;){
      const looks=color.map((c,i)=>`${String(c).padStart(5,'0')} ${near[i].map(([arrow,j])=>arrow+color[j]).sort().join()}`);
      const ranks=new Map([...new Set(looks)].sort().map((look,rank)=>[look,rank]));
      color=looks.map(look=>ranks.get(look));
      if(ranks.size===kinds||ranks.size===count)return {color,size:ranks.size,text:looks.sort().join(';')};
      kinds=ranks.size;
    }
  };
  let now=refine(Array(count).fill(0));
  while(now.size<count){
    const members=new Map();now.color.forEach((c,i)=>members.set(c,[...members.get(c)??[],i]));
    const [color,same]=[...members].filter(([,list])=>list.length>1).sort((a,b)=>a[0]-b[0])[0];
    now=same.map(i=>refine(now.color.map((c,j)=>2*c+(c===color&&j!==i?1:0)))).reduce((a,b)=>b.text<a.text?b:a);
  }
  return now.color; // the new number of every segment
}

/** `moves` of every segment in a cycle of `cycle` rt. Returns {pl, loads, extra: lengths past 1, stretch: per segment the arrows that make it that long,
 * parts: [{glue, redstone, pistons, power}] per segment, where `power` is for pistons
 * that act elsewhere, open: arrows on loops that do not add up to whole blocks, timing}. `timing` is
 * the one with the lowest push limit, or {reason, complete}: if complete, no timing works at all;
 * with a timing, if complete, no other is better. loads is null if the segments cannot reach
 * each other. Segments with fewer than `moves` moves are unfinished: see schedule().
 * `avoid`: the words of timings that turned out impossible to build. `prefer`: words to try first, such as those of the flyer in view. */
export function estimate(count,arrows,moves,cycle,{steps,avoid=[],prefer=[]}={}){
  const place=shapeOrder(count,arrows),from=arrows.map((_,i)=>i);
  const key=({src,dst,kind})=>(place[src]*count+place[dst])*2+(kind==='pull'?1:0);
  from.sort((a,b)=>key(arrows[a])-key(arrows[b]));
  const back=list=>list&&place.map(i=>list[i]),node=[];place.forEach((i,j)=>{node[i]=j;});
  const got=measure(count,from.map(i=>({...arrows[i],src:place[arrows[i].src],dst:place[arrows[i].dst]})),moves,cycle,
    {steps,avoid:avoid.map(words=>node.map(j=>words[j])),prefer:node.map(j=>prefer[j])});
  const {timing}=got;
  return {...got,loads:back(got.loads),extra:back(got.extra),parts:back(got.parts),open:new Set([...got.open].map(i=>from[i])),
    stretch:back(got.stretch?.map(list=>list.map(i=>from[i]))),
    timing:timing.words?{...timing,words:back(timing.words),picks:timing.picks.map(({arrow,y,way,by,sources})=>
      ({arrow:from[arrow],y:node[y],way,by:by.map(b=>({...b,z:node[b.z]})),sources:sources.map(s=>({...s,z:node[s.z]}))}))}:timing};
}
function measure(count,arrows,moves,cycle,options){
  const brought=Array(count).fill(0),pushed=Array(count).fill(0),pulled=Array(count).fill(0),held=Array(count).fill(Infinity);
  for(const {src,dst,kind,moves:n} of arrows){
    brought[src]+=n;(kind==='push'?pushed:pulled)[dst]+=n;held[src]=Math.min(held[src],n);
  }
  // In a short cycle a piston fires only once every few cycles, so it takes that many pistons.
  const rounds=cycle-2*moves>=1?Math.ceil(Math.max(1,4/(cycle-2*moves))):1;
  const blocks=brought.map((_,i)=>blocksOf(pushed[i]*rounds,pulled[i]*rounds));
  // Pulls cost more glue than their own block where they meet other work: beside a row of pushers the row needs a side arm,
  // each further segment that pulls does it from another place, and with more than two pulls the sticky pistons are in each other's way.
  blocks.forEach((block,i)=>{
    const from=arrows.filter(({dst,kind})=>dst===i&&kind==='pull').length;
    if(from)block.glue+=(pushed[i]>1?1:0)+from-1+(pulled[i]>2?1:0);
  });
  // The pistons that each need a power block somewhere else.
  const alone=i=>arrows[i].kind==='pull'||pushed[arrows[i].dst]*rounds===1;
  const result=timing=>{
    const {links,open}=timing.words?{links:reaches(timing,arrows),open:new Set()}:places(count,arrows,1+4*moves/cycle);
    const carried=timing.words?riders(timing,arrows).map(list=>Math.max(...list)):brought.map(n=>Math.max(n,moves-1));
    // Glue that pistons need beside the row.
    const hold=Array(count).fill(0);
    if(timing.words){
      // Pushers that have power at the same time fire in any order, so each of them needs what all their ways need together.
      const same=new Map(timing.picks.map(pick=>[pick,[pick]]));
      for(const pick of timing.picks){
        const races=pick.sources.reduce((a,b)=>b.races.length<a.length?b.races:a,pick.sources[0]?.races??[]);
        for(const t of races){
          const other=timing.picks.find(({y,way})=>y===pick.y&&way.t===t%cycle),both=same.get(pick);
          if(other&&same.get(other)!==both)for(const one of same.get(other)){both.push(one);same.set(one,both);}
        }
      }
      for(const pick of timing.picks){
        const {src,kind}=arrows[pick.arrow],all=same.get(pick).map(({way})=>way),from=pick.sources.map(({z})=>z);
        // A second cell of X in a row (two pistons can share it), or a cell of Y beside it.
        if(all.some(({cells})=>cells>1))hold[src]+=.5;
        if(all.some(({beside})=>beside!==null))hold[pick.y]++;
        // A pusher that Y cannot power stands apart from the row around the redstone of Y: glue on both sides, and more if
        // the power comes from X too.
        if(kind==='push'&&!from.includes(pick.y)){hold[src]++;hold[pick.y]+=from.includes(src)?2:1;}
      }
      // Pistons of one arrow that act at different distances cannot stand at the same block of Y.
      const own=links.filter(({count})=>count);
      own.forEach(({src,dst,kind},i)=>{if(own.findIndex(l=>l.src===src&&l.dst===dst&&l.kind===kind)<i)hold[dst]++;});
      // Another segment that carries a piston for a while needs glue beside it, and a block to get there.
      for(const {by} of timing.picks)for(const {z} of by)hold[z]+=2;
      hold.forEach((n,i)=>{hold[i]=Math.ceil(n);});
    }
    const parts=carried.map((pistons,i)=>({...blocks[i],glue:blocks[i].glue+hold[i],pistons,power:0}));
    const base=parts.map(part=>part.glue+part.redstone+part.pistons);
    const got=solve(count,links,base,held.map((n,i)=>bridges(n===Infinity?0:n*rounds,hold[i])));
    if(!got)return {pl:null,loads:null,extra:null,stretch:null,parts,open,timing};
    if(timing.words){
      // A pusher stands right behind the glue it pushes, a puller right in front of the glue it pulls. So a pull that is
      // behind every push cannot be on the same block, nor in the same row: it needs a block of its own.
      const push=Array(count).fill(Infinity);
      for(const {src,dst,kind,ahead,count:n} of links)if(kind==='push'&&n)push[dst]=Math.min(push[dst],Math.max(got.back[dst],got.back[src]+ahead));
      for(const {src,dst,kind,ahead,count:n} of links)if(kind==='pull'&&n&&push[dst]<Infinity&&Math.min(got.front[dst],got.front[src]+ahead)<push[dst]){
        got.loads[dst]+=n;parts[dst].glue+=n;
      }
    }
    // A power block sits beside the piston when that fires. If its segment does not reach to within a block of there, it needs that much more glue.
    // An observer faces glue beside the piston: glue that is there anyway, if it is of one of the two segments of the arrow.
    const beside=({arrow,way,sources:all})=>{
      const {src,dst,kind}=arrows[arrow],made=mover(timing.words),e=way.e+timing.rounds*cycle;
      const piston=kind==='push'?made(dst,e)-1:made(dst,e+2+way.hold)+2; // past the glue it acts on, that at tick 0
      return all.map(source=>{
        const at=piston-made(source.z,e),low=at+got.back[dst],high=at+got.front[dst];
        const facing=source.type==='observer'&&source.z!==src&&source.z!==dst?1:0;
        return {...source,far:facing+Math.max(0,got.back[source.z]-high-1,low-got.front[source.z]-1),low:low-(kind==='push'),high:high+(kind==='pull')};
      });
    };
    // Pushers stand around power of the segment that they push, if that can fire them. The others, and all sticky pistons, need it from elsewhere.
    const own=({arrow,y,sources:all})=>arrows[arrow].kind==='push'&&!alone(arrow)&&all.some(({z,type})=>z===y&&type==='block');
    if(timing.words)parts.forEach((part,i)=>{
      if(!part.redstone)return;
      const now=Math.ceil(timing.picks.filter(pick=>pick.y===i&&own(pick)).length/2);
      got.loads[i]+=now-part.redstone;part.redstone=now;
    });
    const needs=timing.words?timing.picks.filter(pick=>!own(pick)&&pick.sources.length).map(beside)
      :arrows.flatMap(({moves:n},i)=>alone(i)?Array.from({length:Math.ceil(n)},()=>got.loads.map((_,z)=>({z,type:'block',far:0,low:0,high:0}))):[]);
    const there=[]; // power blocks, each with where the pistons beside it can stand (and a block further: few segments are as short as they could be)
    for(const list of needs.sort((a,b)=>a.length-b.length)){ // where that can be, else a new one on the lightest of them
      const meets=one=>list.find(({z,type,low,high})=>z===one.z&&type===one.type&&low<=one.high+1&&high>=one.low-1);
      const has=there.find(one=>one.left&&meets(one));
      if(has){
        const {low,high}=meets(has);has.left--;has.low=Math.max(has.low,low);has.high=Math.min(has.high,high);continue;
      }
      const weight=({z,far})=>got.loads[z]+1+far,best=list.reduce((a,b)=>weight(b)<weight(a)?b:a);
      got.loads[best.z]+=1+best.far;parts[best.z].power++;parts[best.z].glue+=best.far;there.push({...best,left:SHARE-1});
    }
    // Crowding: a segment meets 3 partners for free; each further one needs a tentacle of glue, each 1 longer
    // than the last (2, 3, 4, ...). The segment or one of its partners grows it, whichever is lightest.
    const tentacles=[];
    partners.forEach((list,i)=>{for(let k=1;k<=list.length-FREE;k++)tentacles.push({len:k+1,list:[i,...list]});});
    for(const {len,list} of tentacles.sort((a,b)=>b.len-a.len)){
      const i=list.reduce((a,b)=>got.loads[b]<got.loads[a]?b:a);
      got.loads[i]+=len;parts[i].glue+=len;
    }
    return {pl:Math.max(...got.loads),...got,parts,open,timing};
  };
  const partners=Array.from({length:count},()=>new Set());
  for(const {src,dst} of arrows)if(src!==dst){partners[src].add(dst);partners[dst].add(src);}
  partners.forEach((set,i)=>{partners[i]=[...set].sort((a,b)=>a-b);});
  const finished=pushed.every((n,i)=>n+pulled[i]===moves);
  const weigh={blocks:blocks.map(({glue,redstone})=>glue+redstone),limit:timing=>result(timing).pl??Infinity,
    sum:timing=>result(timing).loads?.reduce((sum,load)=>sum+1.6**load,0)??Infinity, // all segments count a bit
    power:finished?Math.ceil(arrows.reduce((sum,{moves:n},i)=>sum+(alone(i)?n:0),0)/SHARE):0};
  // Unusual ways for the pistons only if it does not work without.
  let timing;
  for(const more of [0,1,2]){
    const next=schedule(count,arrows,moves,cycle,{...options,weigh,more});
    if(timing)next.complete&&=timing.complete;
    if(!timing||next.words||!next.complete)timing=next;
    if(timing.reason!=='timing'&&timing.reason!=='power')break;
  }
  return result(timing);
}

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
