// One of the builders that make a flyer for the graph together, off the main thread. First it gets {module: the constructor, lines: a port to
// each of the others, me: its number}. Then, as all others do, {job, text: the timing, known: the bytes of a flyer to go on from (or none),
// seed, effort, best: the weight of the lightest flyer so far}, and answers {bytes, weight, marks, smallest: the effort of a new build for this timing is never below that} (lower weights are lighter; marks: of every
// segment where one of its blocks is, from the corner of the flyer, and its load) or {error}; with `timing` another timing may work. On the way it sends flyers that are
// lighter than `best` with {live}, at most one per second. With {explore} the graph of `known` changes too, so the answers have
// {text: the timing}, `effort`: how often the builders meet, `without`: bits for blocks to leave out (`BLOCKS` in timing.rs), `may`: what may change (0: nothing but the blocks, 1: no segment may go, 2: anything), `locked`:
// for every segment that stays as it is x, y and z of one block of its glue, from the corner of all glue (those segments come first in the answers); without a flyer they go on from where they were. All builders run in step and tell each other what they found: see
// tools/src/construct/build/crew.rs. {flyer} alone asks for the timing of a flyer: {text, marks}.
import {instance} from './constructor.js?v=__GRAPH_HASH__';

const EVERY=1000;
let module=null,running=null,now={best:Infinity,sent:-EVERY,show(){}}; // what is being built
let lines=[],me=0,heard=[],wake=()=>{}; // heard: per builder what it sent and this one did not need yet
const page={
  wants:weight=>weight<now.best-1e-9&&performance.now()-now.sent>=EVERY?1:0,
  show(){now.show();},
  tell(to,at,count){lines[to].postMessage({job:now.job,bytes:running.bytes(at,count)});},
  next(from){
    while(heard[from][0]?.job<now.job)heard[from].shift(); // from a build that failed
    if(heard[from][0]?.gone)throw Error('another builder failed');
    return heard[from][0]?.bytes.length??-1;
  },
  take(from,at){new Uint8Array(running.engine.memory.buffer).set(heard[from].shift().bytes,at);},
};
onmessage=async({data:{module:code,lines:ports,me:number,text,known,seed,effort,explore,without=0,may=2,locked=[],flyer,job,best=Infinity}})=>{
  if(code){
    [module,lines,me]=[code,ports,number];heard=lines.map(()=>[]);
    lines.forEach((line,from)=>{if(line)line.onmessage=({data})=>{heard[from].push(data);wake();};});
    return;
  }
  try{
    running??=await instance(module,page);
    const {engine,output,call,bytes}=running;
    const marks=()=>{
      const flat=new Int32Array(bytes(engine.gc_marks(),16*engine.gc_count()).buffer);
      return Array.from({length:flat.length/4},(_,i)=>[...flat.subarray(4*i,4*i+4)]);
    };
    const flyerOf=()=>({bytes:output(),weight:engine.gc_weight(),marks:marks(),
      ...explore&&{text:new TextDecoder().decode(bytes(engine.gc_graph_ptr(),engine.gc_graph_len()))}});
    now={job,best,sent:now.sent,show(){
      now.best=engine.gc_weight();now.sent=performance.now();
      postMessage({job,seed,live:true,...flyerOf()});
    }};
    let good=flyer?call('gc_timing',flyer):explore?call('gc_explore',known,new Uint8Array(Int32Array.from(locked.flat()).buffer),without,may,seed,effort,me,lines.length):call('gc_build',new TextEncoder().encode(text),known,seed,effort,me,lines.length);
    while(good===2){
      await new Promise(resolve=>{wake=resolve;});
      good=engine.gc_go();
    }
    if(!good)return postMessage({job,seed,smallest:engine.gc_smallest(),error:new TextDecoder().decode(output()),timing:true});
    postMessage({job,seed,smallest:engine.gc_smallest(),...flyer?{marks:marks(),text:new TextDecoder().decode(output())}:flyerOf()});
  }catch(error){
    running=null;postMessage({job,seed,error:error.message});
    for(const line of lines)line?.postMessage({job,gone:true});
  }
};
