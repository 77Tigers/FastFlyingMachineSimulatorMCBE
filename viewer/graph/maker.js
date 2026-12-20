// Makes flyers for a graph, round after round, with several builders that work together (builder.js). Two rounds have the same size:
// one starts anew, the other goes on from the lightest flyer so far. Then the next two are twice as large. It stops when it has done
// PATIENCE times the work that it took to get to the lowest PL, so every lower PL makes it go on. Work is counted in steps and not
// in seconds: the same graph gives the same flyer on every computer. (`Search` in tools/src/construct/build.rs does the same.)
const SEEDS=8,FIRST=1/64,PATIENCE=3,LEAST=.25; // builders, the size of the first round (1: the usual steps), and when to stop
const LARGEST=16; // a round is never larger: the next one may have better luck
const EVERY=1000; // ms between two flyers on the screen

let loading=null; // the constructor, compiled once for all builders: it gets faster while it runs, and the next ones profit from that
const load=async()=>{
  const response=await fetch(new URL('../constructor.wasm?v=__CONSTRUCTOR_HASH__',import.meta.url));
  if(!response.ok)throw Error(`could not load the constructor (${response.status})`);
  return WebAssembly.compile(await response.arrayBuffer());
};

/** `found({bytes,marks,weight})` gets lighter and lighter flyers, at most one per second. `ended(failed)` comes once at the end: null, or
 * {error, timing} if there is no flyer; timing: another timing may work. `seeds`: how many builders, a power of two, `most`: so much work in all. */
export function maker({found,ended,seeds=SEEDS,most=Infinity}){
  let workers=[],job=0,got=[],best=null,text='',known=null,forever=false;
  let done=0,enough=0,round=0,size=0; // work so far, work when the lowest PL was found, the number and the size of the round
  let seen=null,shown=0,timer=0; // the lightest one to show, and when the last one was shown
  const lighter=(a,b)=>!b||a.weight<b.weight-1e-9;
  function stop(){workers.forEach(one=>one.terminate());workers=[];clearTimeout(timer);timer=0;}
  function show(one){
    if(seen&&!lighter(one,seen.one))return;
    seen={one,old:false};clearTimeout(timer);
    const wait=shown+EVERY-performance.now();
    if(wait<=0)put();else timer=setTimeout(put,wait);
  }
  function put(){clearTimeout(timer);timer=0;if(!seen||seen.old)return;seen.old=true;shown=performance.now();found(seen.one);}
  function end(failed){put();if(workers.length){stop();ended(failed);}}
  function ask(){
    size=Math.min(FIRST*2**(round>>1),LARGEST,most-done,best&&!forever?Math.max(PATIENCE*enough,LEAST)-done:Infinity);
    if(size<=1e-9)return end(null);
    got=[];job++;
    // The first flyer is often for a graph that was changed a little: what is in view may be close already.
    const from=best?round%2?best.bytes:null:known;
    workers.forEach(one=>one.postMessage({job,text,seed:round,effort:size,best:seen?.one.weight??Infinity,known:from??new Uint8Array()}));
  }
  function next(){
    done+=size;round++;
    const lightest=got.filter(one=>one.bytes).sort((a,b)=>a.weight-b.weight)[0];
    if(!lightest&&!best&&(size>=.25||done>=most-1e-9))return end({error:got[0].error,timing:got.every(one=>one.timing)});
    if(lightest&&lighter(lightest,best)){
      if(!best||Math.floor(lightest.weight)<Math.floor(best.weight))enough=done;
      best=lightest;show(best);
    }
    if(workers.length)ask(); // else it was stopped by what it found
  }
  return {
    get busy(){return workers.length>0;},
    get hasFlyer(){return !!seen;},
    stop,
    /** Shows the lightest flyer, if that had to wait, and stops. */
    finish(){if(workers.length){stop();put();}},
    /** Goes on until it is told to stop, or not. */
    keepGoing(on){forever=on;},
    /** Builds `timing` (text). `from`: the bytes of a flyer to go on from, or null. `beat`: only lighter ones are worth showing. */
    start(timing,from=null,beat=Infinity){
      stop();text=timing;known=from;best=null;seen=beat<Infinity?{one:{weight:beat},old:true}:null;done=enough=round=shown=0;
      workers=Array.from({length:seeds},()=>{
        const one=new Worker(new URL('./builder.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
        one.onerror=()=>{if(workers.length){stop();ended({error:'the constructor did not load'});}};
        one.onmessage=({data})=>{
          if(data.job!==job||!workers.length)return;
          if(data.live)show(data);else if(got.push(data)===workers.length)next();
        };
        return one;
      });
      // Everyone gets a line to everyone else.
      const lines=workers.map(()=>workers.map(()=>null));
      for(let a=0;a<seeds;a++)for(let b=0;b<a;b++){
        const line=new MessageChannel();
        lines[a][b]=line.port1;lines[b][a]=line.port2;
      }
      const mine=workers;
      (loading??=load()).then(module=>{
        if(workers!==mine)return;
        workers.forEach((one,me)=>one.postMessage({module,lines:lines[me],me},lines[me].filter(Boolean)));
        ask();
      },error=>{
        loading=null;
        if(workers===mine){stop();ended({error:error.message});}
      });
    },
  };
}
