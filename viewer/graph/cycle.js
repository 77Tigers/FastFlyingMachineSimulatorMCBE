// Carry graph: bodies are nodes, and an arrow X -> Y counts the pushes or pulls of Y
// per cycle made by pistons that X brought there. If X1 and X2 take turns at that by chance, they have a line to a dot, and the arrow comes from that.
import {parseFlyer} from '../flyer-io.js?v=__IO_HASH__';
import {dotNumber} from './estimate.js?v=__GRAPH_HASH__';
import {identify,movesOf,applyMoves,shovedBy,beside} from './blocks.js?v=__GRAPH_HASH__';

const WARM=200,SHORT=600,LONG=6200,MOST=6;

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
  let heaviest=0,top=null;             // the most blocks in any move, also while it starts and without glue; top: that move {piston, blocks, pull}
  const moved=bodies.map(()=>[]);      // moved[body][tick] = 1 when it moved
  const loads=bodies.map(()=>[]);      // [tick, blocks moved with it]
  const most=new Map();                // piston -> the most blocks that it moved, also while the flyer starts
  const acts=new Map(),rides=new Map();// piston -> [[tick, bodies, pull]] / [[tick, bodies]]
  const add=(map,id,value)=>map.has(id)?map.get(id).push(value):map.set(id,[value]);
  return {
    get tick(){return tick;},
    record(bytes,shift){
      origin=origin.map((value,i)=>value-shift[i]);
      for(const list of moved)list.push(0);
      const flyer=parseFlyer(bytes),moves=movesOf(flyer,origin);
      for(const move of moves){
        const {piston,pull,from}=move,own=new Set(from),actor=at.get(piston);
        if(from.length>heaviest){heaviest=from.length;top={piston:actor,blocks:from.map(pos=>at.get(pos)),pull};}
        if(actor!==undefined)most.set(actor,Math.max(most.get(actor)||0,from.length));
        const ids=from.map(pos=>at.get(pos)).filter(id=>id!==undefined);
        const hit=[...new Set(ids.map(id=>bodyOf[id]).filter(b=>b>=0))].sort((a,b)=>a-b);
        if(!hit.length)continue;
        for(const b of hit){moved[b][tick]=1;loads[b].push([tick,from.length]);}
        if(actor!==undefined)add(acts,actor,[tick,hit,pull,hit.length>1?shovedBy(move,at,bodyOf):new Map()]);
        for(const pos of from){ // with the bodies that it hangs on, or just with all if something pushes it
          const id=at.get(pos);if(id===undefined||bodyOf[id]>=0)continue;
          const on=hit.length>1?hit.filter(b=>beside(pos).some(next=>own.has(next)&&bodyOf[at.get(next)]===b)):hit;
          add(rides,id,[tick,on.length?on:hit]);
        }
      }
      applyMoves(at,moves);tick++;
    },
    graph(){
      const repeat=cycleOf(moved,WARM,tick),events=new Map();
      for(const [piston,list] of acts){
        // A push can move several bodies at once. The piston belongs to the one
        // common to all its pushes, else to the one it moves most often.
        const count=new Map();
        for(const [,hit,,shoved] of list)for(const b of hit)if(!shoved.has(b))count.set(b,(count.get(b)||0)+1);
        const owner=[...count].sort((a,b)=>b[1]-a[1]||b[0]-a[0])[0][0];
        const ridden=rides.get(piston)||[],alone=new Map();
        for(const [,hit] of ridden)if(hit.length===1)alone.set(hit[0],(alone.get(hit[0])||0)+1);
        let next=0,bringer=owner;
        for(const [t,hit,pull,shoved] of list){
          for(;next<ridden.length&&ridden[next][0]<t;next++)if(!ridden[next][1].includes(owner))
            bringer=ridden[next][1].reduce((a,b)=>(alone.get(b)||0)>(alone.get(a)||0)?b:a);
          if(t<WARM||bringer===owner)continue;
          for(const dst of hit){ // an arrow for each body that it moves, from the one that shoves it if it does not move that itself
            const [src,by,how]=shoved.has(dst)?[...shoved.get(dst),false]:[bringer,piston,pull];
            if(dst!==src)add(events,`${src}>${dst}:${how}`,[t,by]);
          }
        }
      }
      // Pistons that fire once in several cycles: those together are the cycle.
      const exactly=lists=>rounds=>{
        const long=rounds*repeat,times=Math.floor((tick-WARM)/long);
        return times>1&&[...lists.values()].every(list=>{
          const at=new Map();
          for(const [t] of list)if(t>=tick-times*long)at.set(t%long,(at.get(t%long)||0)+1);
          return [...at.values()].every(n=>n%times===0);
        });
      };
      const found=lists=>repeat?Array.from({length:MOST},(_,i)=>i+1).find(exactly(lists)):0;
      // Where chance decides who brings a piston, that piston may still make the same moves in every cycle.
      const does=new Map();
      for(const [id,list] of events)for(const one of list)add(does,`${id.split('>')[1]} ${one[1]}`,one);
      const rounds=found(events),cycle=repeat&&repeat*(rounds||found(does)||1),cycles=cycle?Math.floor((tick-WARM)/cycle):(tick-WARM)/10;
      const from=cycle?tick-cycles*cycle:WARM;
      const made=[...events].flatMap(([id,list])=>{
        const [,src,dst,pull]=/(\d+)>(\d+):(\w+)/.exec(id);
        return list.filter(([t])=>t>=from).map(([t,piston])=>({src:Number(src),dst:Number(dst),kind:pull==='true'?'pull':'push',tick:cycle&&t%cycle,piston}));
      });
      // Who brings the pistons that make a move, as different ones may do so in other cycles.
      const who=new Map(),sameMove=({dst,kind,tick})=>`${dst} ${kind} ${tick}`;
      if(repeat&&!rounds)for(const one of made)who.set(sameMove(one),(who.get(sameMove(one))??new Set()).add(one.src));
      const dots=[],arrows=new Map();
      for(const {src,dst,kind,tick,piston} of made){
        const all=[...who.get(sameMove({dst,kind,tick}))??[src]].sort((a,b)=>a-b);let node=src;
        if(all.length>1){
          let k=dots.findIndex(dot=>dot.join()===all.join());if(k<0)k=dots.push(all)-1;
          node=dotNumber(k);
        }
        const id=`${node}>${dst}:${kind}`;if(!arrows.has(id))arrows.set(id,{src:node,dst,kind,times:0,pistons:new Set(),ticks:new Set()});
        const edge=arrows.get(id);edge.times++;edge.pistons.add(piston);if(cycle)edge.ticks.add(tick);
      }
      const edges=[...arrows.values()].map(({src,dst,kind,times,pistons,ticks})=>({src,dst,kind,moves:Math.round(1e6*times/cycles)/1e6,pistons:[...pistons],ticks:[...ticks].sort((a,b)=>a-b)}));
      const nodes=bodies.map((body,b)=>{
        const [,load]=loads[b].reduce((most,now)=>now[0]>=from&&now[1]>most[1]?now:most,[0,0]);
        return {name:body.name,material:body.material,cells:body.members.length,length:body.length,x:body.x,y:body.y,z:body.z,
          moves:moved[b].slice(from).reduce((sum,value)=>sum+value,0)/cycles,load,
          word:cycle?Array.from({length:cycle},(_,t)=>moved[b][from+(t-from%cycle+cycle)%cycle]):null};
      });
      return {cycle,cycles,exact:!!cycle&&edges.every(({moves})=>Number.isInteger(moves)),sure:!!rounds,heaviest,top,pistons:acts.size,pistonLoads:most,nodes,dots,edges};
    },
  };
}

const gcd=(a,b)=>b?gcd(b,a%b):a;
/** The graph of a run, counted over a cycle of so many rt, if all bodies repeat their moves in that: they may do so in half the cycle that a flyer was drawn with. */
export function inCycle(graph,cycle){
  const own=graph.cycle;
  if(!own||own===cycle||!graph.nodes.every(({word})=>word.every((moves,t)=>moves===word[(t+cycle)%own])))return graph;
  const often=cycle/own,step=gcd(cycle,own),all=[...Array(cycle).keys()];
  return {...graph,cycle,cycles:graph.cycles/often,
    nodes:graph.nodes.map(node=>({...node,moves:node.moves*often,word:all.map(t=>node.word[t%own])})),
    edges:graph.edges.map(edge=>({...edge,moves:edge.moves*often,ticks:all.filter(t=>edge.ticks.some(tick=>(tick-t)%step===0))}))};
}

/** Simulate and report graphs. A graph that repeats exactly is final after a short run; if the
 * random update order decides who brings a piston, go on to see all who may. `step` advances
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
  while(!graph.sure&&graph.cycle&&record.tick<LONG&&performance.now()-began<budget){
    report({graph,done:false});
    await run(Math.min(LONG,record.tick*2));
    if(cancelled())return;
    graph=record.graph();
  }
  report({graph,done:true});
}
