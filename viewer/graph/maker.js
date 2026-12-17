// Makes flyers for a graph, round after round: first a quick one, then it goes on from the lightest until that brings nothing more.
// Each round runs several builders with other random numbers, and the lightest flyer wins.
const SEEDS=8,ROUNDS=[.25,1,4],MOST=8; // builders per round, how much work each round, the last kind repeated as long as it helps

/** `found({bytes,marks,weight})` gets every flyer that is lighter than the ones before. `ended(failed)` comes once at the end: null, or
 * {error, timing} if there is no flyer; timing: another timing may work. `seeds`: builders per round, `rounds`: the work of each round, the
 * last one repeated as long as it helps. */
export function maker({found,ended,seeds=SEEDS,rounds=ROUNDS}){
  let workers=[],job=0,got=[],best=null,round=0,level=0,seed=0,text='',known=null;
  function stop(){workers.forEach(one=>one.terminate());workers=[];}
  function ask(){
    got=[];job++;
    // A known flyer may be far from this graph: in the first round half of them start anew.
    workers.forEach((one,i)=>one.postMessage({job,text,seed:seed++,effort:rounds[level],known:best?.bytes??(i%2?null:known)??new Uint8Array()}));
  }
  function next(){
    const lightest=got.filter(one=>one.bytes).sort((a,b)=>a.weight-b.weight)[0],better=lightest&&(!best||lightest.weight<best.weight-1e-9);
    if(!lightest&&!best){stop();return ended({error:got[0].error,timing:got.every(one=>one.timing)});}
    if(better){best=lightest;found(best);}
    if(!workers.length)return; // stopped by what it found
    if((!better&&level===rounds.length-1)||++round>=MOST){stop();return ended(null);}
    level=Math.min(level+1,rounds.length-1);ask();
  }
  return {
    get busy(){return workers.length>0;},
    get hasFlyer(){return !!best;},
    stop,
    /** Builds `timing` (text). `from`: the bytes of a flyer to go on from, or null. */
    start(timing,from=null){
      stop();text=timing;known=from;best=null;round=level=seed=0;
      workers=Array.from({length:seeds},()=>{
        const one=new Worker(new URL('./builder.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
        one.onerror=()=>{if(workers.length){stop();ended({error:'the constructor did not load'});}};
        one.onmessage=({data})=>{if(data.job===job&&workers.length&&got.push(data)===workers.length)next();};
        return one;
      });
      ask();
    },
  };
}
