// Carry graph: bodies are nodes, and an arrow X -> Y counts the pushes or pulls of Y
// per cycle made by pistons that X brought there.
import {parseFlyer} from '../flyer-io.js?v=__IO_HASH__';
import {identify,movesOf,applyMoves} from './blocks.js?v=__GRAPH_HASH__';

const WARM=200,SHORT=600,LONG=6200;

/** Smallest number of ticks (1 rt each) after which every body repeats its moves, or null. */
function cycleOf(history,from,to){
  for(let p=1;2*p<=to-from;p++){
    if(history.every(moved=>{for(let t=from;t+p<to;t++)if(moved[t]!==moved[t+p])return false;return true;}))return p;
  }
  return null;
}

/** Records who moved what, tick by tick; `graph()` turns the record into arrows. */
export function recorder(bytes){
  const start=parseFlyer(bytes),{at,bodyOf,bodies}=identify(start);
  let origin=[0,0,0],tick=0;
  const moved=bodies.map(()=>[]);      // moved[body][tick] = 1 when it moved
  const loads=bodies.map(()=>[]);      // [tick, blocks moved with it]
  const acts=new Map(),rides=new Map();// piston -> [[tick, bodies, pull]] / [[tick, bodies]]
  const add=(map,id,value)=>map.has(id)?map.get(id).push(value):map.set(id,[value]);
  return {
    get tick(){return tick;},
    record(bytes,shift){
      origin=origin.map((value,i)=>value-shift[i]);
      for(const list of moved)list.push(0);
      const flyer=parseFlyer(bytes),moves=movesOf(flyer,origin);
      for(const {piston,pull,from} of moves){
        const ids=from.map(pos=>at.get(pos)).filter(id=>id!==undefined);
        const hit=[...new Set(ids.map(id=>bodyOf[id]).filter(b=>b>=0))].sort((a,b)=>a-b);
        if(!hit.length)continue;
        for(const b of hit){moved[b][tick]=1;loads[b].push([tick,from.length]);}
        const actor=at.get(piston);
        if(actor!==undefined)add(acts,actor,[tick,hit,pull]);
        for(const id of ids)if(bodyOf[id]<0)add(rides,id,[tick,hit]);
      }
      applyMoves(at,moves);tick++;
    },
    graph(){
      const cycle=cycleOf(moved,WARM,tick);
      const cycles=cycle?Math.floor((tick-WARM)/cycle):(tick-WARM)/10;
      const from=cycle?tick-cycles*cycle:WARM;
      const edges=new Map();
      for(const [piston,list] of acts){
        // A push can move several bodies at once. The piston belongs to the one
        // common to all its pushes, else to the one it moves most often.
        const count=new Map();
        for(const [,hit] of list)for(const b of hit)count.set(b,(count.get(b)||0)+1);
        const owner=[...count].sort((a,b)=>b[1]-a[1]||b[0]-a[0])[0][0];
        const ridden=rides.get(piston)||[],alone=new Map();
        for(const [,hit] of ridden)if(hit.length===1)alone.set(hit[0],(alone.get(hit[0])||0)+1);
        let next=0,bringer=owner;
        for(const [t,hit,pull] of list){
          for(;next<ridden.length&&ridden[next][0]<t;next++)if(!ridden[next][1].includes(owner))
            bringer=ridden[next][1].reduce((a,b)=>(alone.get(b)||0)>(alone.get(a)||0)?b:a);
          if(t<from||bringer===owner)continue;
          for(const dst of hit)if(dst!==bringer){ // one arrow for each body it moves
            const id=`${bringer}>${dst}:${pull}`;
            if(!edges.has(id))edges.set(id,{src:bringer,dst,kind:pull?'pull':'push',moves:0,pistons:new Set()});
            const edge=edges.get(id);edge.moves+=1/cycles;edge.pistons.add(piston);
          }
        }
      }
      const nodes=bodies.map((body,b)=>({name:body.name,material:body.material,cells:body.members.length,
        x:body.x,y:body.y,z:body.z,
        moves:moved[b].slice(from).reduce((sum,value)=>sum+value,0)/cycles,
        load:loads[b].reduce((max,[t,load])=>t>=from?Math.max(max,load):max,0)}));
      return {cycle,cycles,pistons:acts.size,nodes,edges:[...edges.values()]
        .map(edge=>({...edge,moves:Math.round(edge.moves*1e6)/1e6,pistons:[...edge.pistons]}))};
    },
  };
}

/** Simulate and report graphs. Whole numbers are final after a short run; if the
 * random update order decides who brings a piston, keep averaging. `step` advances
 * one tick; `report` gets {graph, done} or {progress}. Stops after `budget` ms, or
 * as soon as `cancelled()` is true. */
export async function analyse(bytes,step,report,{budget=20000,cancelled=()=>false}={}){
  const record=recorder(bytes),began=performance.now();
  let lastPause=began;
  const run=async until=>{
    while(record.tick<until&&!cancelled()){
      const result=step(bytes,record.tick+1);bytes=result.bytes;record.record(bytes,result.shift);
      if(performance.now()-lastPause<100)continue;
      report({progress:record.tick/SHORT});
      await new Promise(resolve=>setTimeout(resolve)); // let a newer request in
      lastPause=performance.now();
    }
  };
  await run(SHORT);
  if(cancelled())return;
  let graph=record.graph();
  while(graph.edges.some(edge=>edge.moves%1)&&graph.cycle&&record.tick<LONG&&performance.now()-began<budget){
    report({graph,done:false});
    await run(Math.min(LONG,record.tick*2));
    if(cancelled())return;
    graph=record.graph();
  }
  report({graph,done:true});
}
