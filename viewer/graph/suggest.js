// Suggestions: small changes of a carry graph that lower its push limit, by the estimate. As the squeezers change flyers, each suggester
// here has its own idea of what to change, from what makes the heaviest segments heavy. Every change keeps the speed: each segment keeps
// its moves per cycle and the cycle stays. A short search puts a few changes together, as several segments are often equally heavy.
// Random changes take part too: built from the flyer, they find lighter flyers that the suggesters miss. tools/graph_suggest.mjs and
// flyers/WIP/experiments/one_page_20261217 (change_study.mjs, NOTES.md) compare the suggesters with random changes; two that did no
// better than random (a light segment carries a heavy one's piston; a push becomes a pull) were taken out.
import {bringers} from './estimate.js?v=__GRAPH_HASH__';

const R=Math.round;
/** How good a graph is: its push limit, then how many segments are that heavy, then all loads a bit. Null if it has no timing. */
export function scoreOf(result){
  if(!result?.loads||!result.timing?.words)return null;
  const pl=R(result.pl);
  return {pl,top:result.loads.filter(load=>R(load)===pl).length,weight:result.loads.reduce((sum,load)=>sum+1.6**load,0)};
}
export const compare=(a,b)=>a.pl-b.pl||a.top-b.top||a.weight-b.weight;

/** A graph is {count, dots, arrows: [{src,dst,kind,moves}], moves, cycle}; the dots stay as they are. The same graph, written the same way. */
export const keyOf=({count,arrows})=>`${count}|${arrows.map(({src,dst,kind,moves})=>`${src}${kind[1]}${dst}:${moves}`).sort().join(' ')}`;

/** One move that arrow `i` makes is made by `src` instead, as a `kind`. */
function give(arrows,i,src,kind){
  const {dst}=arrows[i],out=arrows.map(arrow=>({...arrow}));
  out[i].moves--;
  const to=out.find(arrow=>arrow.src===src&&arrow.dst===dst&&arrow.kind===kind);
  if(to)to.moves++;else out.push({src,dst,kind,moves:1});
  return out.filter(arrow=>arrow.moves>0);
}
const other=kind=>kind==='push'?'pull':'push';

/** What the suggesters know about a graph and its estimate. `real`: the loads of a flyer of the graph, to go by instead of the estimate. */
export function factsOf(graph,result,real=result.loads){
  const {count,dots=[],arrows}=graph,loads=real.map(R),pl=Math.max(...loads);
  const pushed=Array(count).fill(0),pulled=Array(count).fill(0),partners=Array.from({length:count},()=>new Set());
  for(const {src,dst,kind,moves} of arrows){(kind==='push'?pushed:pulled)[dst]+=moves;for(const by of bringers(dots,src)){partners[by].add(dst);partners[dst].add(by);}}
  const lightest=loads.map((_,i)=>i).sort((a,b)=>loads[a]-loads[b]||a-b);
  return {loads,pl,heavy:lightest.filter(i=>loads[i]===pl).reverse(),lightest,pushed,pulled,partners};
}

// Each suggester: (graph, estimate, facts) -> changes [{arrows, count, did: what it did, for the text}], the most promising first.
// `did` lists steps {move: [src, dst, kind], to: [src, kind]} or {added: n}: a move of dst made by another segment or in another way, a new segment.
const step=(arrows,i,src,kind)=>({move:[arrows[i].src,arrows[i].dst,arrows[i].kind],to:[src,kind]});
const moved=(graph,i,src,kind)=>({arrows:give(graph.arrows,i,src,kind),count:graph.count,did:[step(graph.arrows,i,src,kind)]});
export const SUGGESTERS={
  /** A heavy segment that is long: an arrow that makes it long changes way or source. */
  shorten(graph,result,{heavy,lightest}){
    const out=[];
    for(const h of heavy)for(const i of result.stretch?.[h]??[]){
      const arrow=graph.arrows[i];
      out.push(moved(graph,i,arrow.src,other(arrow.kind)));
      for(const z of lightest.slice(0,3))if(z!==arrow.src&&z!==arrow.dst)out.push(moved(graph,i,z,arrow.kind));
    }
    return out;
  },
  /** A heavy segment with more than three partners needs tentacles: a single move with one partner goes to another partner. */
  partners(graph,_,{heavy,partners}){
    const out=[];
    for(const h of heavy)if(partners[h].size>3)graph.arrows.forEach((arrow,i)=>{
      if(arrow.moves!==1||(arrow.src!==h&&arrow.dst!==h))return;
      if(arrow.dst===h){for(const p of partners[h])if(p!==arrow.src)out.push(moved(graph,i,p,arrow.kind));}
      else for(const z of partners[arrow.dst])if(z!==h)out.push(moved(graph,i,z,arrow.kind));
    });
    return out;
  },
  /** A pusher alone at a segment needs a power block elsewhere; a second pusher shares the redstone between them: one pull becomes a push. */
  power(graph,_,{pushed}){
    const out=[];
    graph.arrows.forEach((arrow,i)=>{if(arrow.kind==='pull'&&pushed[arrow.dst]===1)out.push(moved(graph,i,arrow.src,'push'));});
    return out;
  },
  /** A new segment takes over half of what a heavy segment brings; the lightest segment pushes it. (+1 segment) */
  helper(graph,_,{heavy,lightest}){
    const out=[],n=graph.count;
    for(const h of heavy){
      const own=graph.arrows.flatMap((arrow,i)=>arrow.src===h?Array(arrow.moves).fill(i):[]);
      if(own.length<2)continue;
      for(const z of lightest.filter(z=>z!==h).slice(0,2)){
        let arrows=graph.arrows.map(arrow=>({...arrow}));const did=[{added:n}];
        for(let k=0;k<Math.ceil(own.length/2);k++){
          const i=arrows.findIndex(arrow=>arrow.src===h&&arrow.dst!==n);
          did.push(step(arrows,i,n,arrows[i].kind));arrows=give(arrows,i,n,arrows[i].kind);
        }
        arrows.push({src:z,dst:n,kind:'push',moves:graph.moves});
        out.push({arrows,count:n+1,did});
      }
    }
    return out;
  },
  /** A link at the end of a chain: a new segment pulls a segment that a heavy one pushes, once, so that the heavy one carries one piston less;
   * the segment that it pulls pushes it. (+1 segment) */
  link(graph,_,{heavy}){
    const out=[],n=graph.count;
    for(const h of heavy)graph.arrows.forEach((arrow,i)=>{
      if(arrow.src!==h||arrow.kind!=='push')return;
      const arrows=give(graph.arrows,i,n,'pull');
      arrows.push({src:arrow.dst,dst:n,kind:'push',moves:graph.moves});
      out.push({arrows,count:n+1,did:[{added:n},step(graph.arrows,i,n,'pull')]});
    });
    return out;
  },
};

/** The steps of a suggestion in words, with `name(i)` for segment i. Moves to a new segment are told with it. */
export const describe=(did,name)=>{
  const how=kind=>kind==='push'?'pushed':'pulled',parts=[];
  for(const step of did){
    const grown=step.move&&parts.find(part=>part.added===step.to[0]);
    if(step.added!==undefined)parts.push({added:step.added,from:[],taken:0});
    else if(grown){grown.taken++;if(!grown.from.includes(step.move[0]))grown.from.push(step.move[0]);}
    else parts.push(step);
  }
  return parts.map(part=>{
    if(part.added!==undefined)return `new segment ${name(part.added)} takes ${part.taken} move${part.taken>1?'s':''} from ${part.from.map(name).join(', ')}`;
    const {move:[src,dst,kind],to:[by,way]}=part;
    return by===src?`${name(dst)}: ${how(way)}, not ${how(kind)}, by ${name(src)}`:`${name(dst)}: ${how(way)} by ${name(by)}, not ${how(kind)} by ${name(src)}`;
  }).join(' · ');
};

/** Changes of the same kinds at random, the same ones every time for the same graph: what the suggesters have to beat. */
export function randomChanges(graph,_,__,seed=1){
  const out=[];
  graph.arrows.forEach((arrow,i)=>{for(let z=0;z<graph.count;z++)if(z!==arrow.dst)for(const kind of ['push','pull'])if(z!==arrow.src||kind!==arrow.kind)out.push(moved(graph,i,z,kind));});
  let random=seed*2654435761%2147483647||1;
  for(let i=out.length-1;i>0;i--){random=random*48271%2147483647;const j=random%(i+1);[out[i],out[j]]=[out[j],out[i]];}
  return out;
}

/** Changes from the suggesters `names`, taking turns, `per` from each, and with `random` as many random changes. */
export function smartChanges(names=Object.keys(SUGGESTERS),{random=true}={}){
  return (graph,result,facts,seed,per)=>{
    const lists=names.map(name=>SUGGESTERS[name](graph,result,facts).slice(0,per).map(change=>({...change,by:name}))),out=[];
    if(random)lists.push(randomChanges(graph,result,facts,seed).slice(0,per).map(change=>({...change,by:'random'})));
    for(let k=0;k<per;k++)for(const list of lists)if(list[k])out.push(list[k]);
    return out;
  };
}

/** Looks for changes, up to `depth` of them together, that lower the push limit of `graph` by the estimate. Yields every such suggestion
 * when found: {graph, result, score, did: the steps}; returns how many estimates it took. `estimate`: see `estimator` in constructor.js, `start`: that of `graph` if known.
 * `budget`: estimates at most, `width`: graphs kept per round, `per`: changes from each suggester and graph. Each estimate uses `steps`. */
export function* suggest(graph,{estimate,start,changes=smartChanges(),budget=80,width=3,depth=3,per=4,steps=20000,prefer=[]}={}){
  const first=start??estimate(graph.count,graph.arrows,graph.moves,graph.cycle,{steps,prefer,dots:graph.dots}),score=scoreOf(first);
  if(!score)return 0;
  let used=start?0:1,beam=[{graph,result:first,score,did:[]}];
  const seen=new Set([keyOf(graph)]);
  for(let round=0;round<depth&&beam.length&&used<budget;round++){
    const next=[];
    for(const [n,node] of beam.entries()){
      const facts=factsOf(node.graph,node.result);
      for(const change of changes(node.graph,node.result,facts,n+1,per)){
        const changed={...graph,count:change.count,arrows:change.arrows},key=keyOf(changed);
        if(seen.has(key))continue;
        if(used>=budget)break;
        seen.add(key);used++;
        const result=estimate(changed.count,changed.arrows,graph.moves,graph.cycle,{steps,prefer,dots:graph.dots}),got=scoreOf(result);
        if(!got||got.pl>score.pl)continue;
        const found={graph:changed,result,score:got,did:[...node.did,...change.did],by:[...node.by??[],change.by]};
        if(got.pl<score.pl)yield found;else next.push(found);
      }
    }
    // Go on from the best that are as heavy as before: fewer heaviest segments, or lighter ones.
    beam=next.sort((a,b)=>compare(a.score,b.score)).slice(0,width);
  }
  return used;
}
