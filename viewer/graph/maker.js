// Makes flyers for a graph, round after round, with several builders that work together (builder.js). Two rounds have the same size:
// one starts anew, the other goes on from the lightest flyer so far. Then the next two are twice as large. With several timings every one of them gets such a new start. It stops when it has done
// PATIENCE times the work that it took to get to the lowest PL, so every lower PL makes it go on. Work is counted in steps and not
// in seconds: the same graph gives the same flyer on every computer. (`Search` in tools/src/construct/build.rs does the same.)
// To explore it first does that for the graph as it is, then it goes on from the lightest flyer with small changes of the graph itself (tools/src/construct/build/explore.rs): the
// builders keep what they found, so every round goes on where the last one stopped.
import {load} from './constructor.js?v=__GRAPH_HASH__';

const SEEDS=8,FIRST=1/64,PATIENCE=3,LEAST=.25; // builders, the size of the first round (1: the usual steps), and when to stop
const LARGEST=16; // a round is never larger: the next one may have better luck
const EXPLORE=8,ENOUGH=400; // how often the builders meet in a round of exploring, and after how many times it may stop at the earliest
const EVERY=1000; // ms between two flyers on the screen

/** `found({bytes,marks,weight})` gets lighter and lighter flyers, at most one per second. `ended(failed)` comes once at the end: null, or
 * {error, timing} if there is no flyer; timing: another timing may work. `seeds`: how many builders, a power of two, `most`: so much work in all; `effort()`: so many times as much work before it stops, asked every round. A flyer of another graph
 * has `explored`. `went(share,exploring)`: this much of
 * the work is done if nothing lighter comes, null if it goes on until it is told to stop. */
export function maker({found,ended,went=()=>{},seeds=SEEDS,most=Infinity,effort=()=>1}){
  let workers=[],job=0,got=[],best=null,texts=[],text='',known=null,forever=false;
  let explores='',exploring=false,fresh=false,without=0,rules={},given=null; // how the graph may change, whether that has begun, and whether this round starts from nothing; then: blocks to leave out (bits), {may, locked} as in builder.js; given: the flyer to start from
  let done=0,enough=0,round=0,size=0,smallest=0; // work so far, work when the lowest PL was found, the number and the size of the round, the smallest that a new build can be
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
    if(explores&&!exploring&&(explores==='now'||best&&done>=effort()*Math.max(PATIENCE*enough,LEAST)-1e-9)){exploring=true;done=enough=round=0;fresh=false;}
    const endless=forever&&(exploring||!explores);
    const until=effort()*Math.max(PATIENCE*enough,exploring?ENOUGH:LEAST);
    went(endless||!best?null:Math.min(1,done/until),exploring);
    if(exploring){
      if(!endless&&done>=until)return end(null);
      size=EXPLORE;got=[];job++;
      const from=round?new Uint8Array():best.bytes;
      return workers.forEach(one=>one.postMessage({job,explore:true,without,...rules,seed:0,effort:size,best:seen?.one.weight??Infinity,known:from}));
    }
    const turn=round%(texts.length+1);
    size=Math.min(Math.max(FIRST,smallest)*2**Math.floor(round/(texts.length+1)),LARGEST,most*effort()-done,best&&!endless?until-done:Infinity);
    if(size<=1e-9)return end(null);
    got=[];job++;
    // The first flyer is often for a graph that was changed a little: what is in view may be close already.
    const anew=turn<texts.length,from=best?anew?null:best.bytes:known;
    fresh=!from;text=anew?texts[turn]:best?.text??texts[0];
    workers.forEach(one=>one.postMessage({job,text,seed:round,effort:size,best:seen?.one.weight??Infinity,known:from??new Uint8Array()}));
  }
  function next(){
    smallest=got[0].smallest??0;
    done+=fresh?Math.max(size,smallest):size;round++;
    const lightest=got.filter(one=>one.bytes).sort((a,b)=>a.weight-b.weight)[0];
    if(!lightest&&exploring)return end({error:got[0].error});
    const none=!lightest&&!best&&round>=texts.length&&(size>=Math.min(LARGEST,.25*effort())||done>=most*effort()-1e-9);
    if(none&&explores){best=given;explores='now';return ask();} // this graph cannot be built, but others can
    if(none)return end({error:got[0].error,timing:got.every(one=>one.timing)});
    if(lightest&&lighter(lightest,best)){
      if(!best||Math.floor(lightest.weight)<Math.floor(best.weight))enough=done;
      best={text,...lightest,explored:exploring};show(best);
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
    /** Builds `timings` (texts), as light as one of them gets. `from`: the bytes of a flyer to go on from, or null. `beat`: only lighter ones are worth showing.
     * `explore`: 'on' to change the graph too once it is as light as it gets, 'now' at once; `leave`: without these blocks then (bits), and `limits`:
     * {may, locked} as in builder.js. A `beat` of 999 is for a flyer that has such blocks. */
    start(timings,from=null,beat=Infinity,explore='',leave=0,limits={}){
      stop();without=leave;texts=timings;known=from;explores=explore;exploring=false;rules=limits;given={bytes:from,weight:beat};best=explore==='now'||explore&&beat<999?given:null;seen=beat<Infinity?{one:{weight:beat},old:true}:null;done=enough=round=shown=smallest=0;
      workers=Array.from({length:seeds},()=>{
        const one=new Worker(new URL('./builder.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
        one.onerror=()=>{if(workers.length){stop();ended({error:'the constructor did not load'});}};
        one.onmessage=({data})=>{
          if(data.job!==job||!workers.length)return;
          if(data.live)show({...data,explored:exploring});else if(got.push(data)===workers.length)next();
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
      load().then(module=>{
        if(workers!==mine)return;
        workers.forEach((one,me)=>one.postMessage({module,lines:lines[me],me},lines[me].filter(Boolean)));
        ask();
      },error=>{
        if(workers===mine){stop();ended({error:error.message});}
      });
    },
  };
}
