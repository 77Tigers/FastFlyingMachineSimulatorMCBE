// One of the builders that make a flyer for the graph together, off the main thread. First it gets {module: the constructor, lines: a port to
// each of the others, me: its number}. Then, as all others do, {job, text: the timing, known: the bytes of a flyer to go on from (or none),
// seed, effort, best: the weight of the lightest flyer so far}, and answers {bytes, weight, marks} (lower weights are lighter; marks: of every
// segment where one of its blocks is, from the corner of the flyer, and its load) or {error}; with `timing` another timing may work. On the way it sends flyers that are
// lighter than `best` with {live}, at most one per second. With {explore} the graph of `known` changes too, so the answers have
// {text: the timing}, `effort`: how often the builders meet, `without`: bits for blocks to leave out (`BLOCKS` in timing.rs); without a flyer they go on from where they were. All builders run in step and tell each other what they found: see
// tools/src/construct/build/crew.rs. {flyer} alone asks for the timing of a flyer: {text, marks}.
const EVERY=1000;
let module=null,engine=null,now={best:Infinity,sent:-EVERY,show(){}}; // what is being built
let lines=[],me=0,heard=[],wake=()=>{}; // heard: per builder what it sent and this one did not need yet
const page={
  wants:weight=>weight<now.best-1e-9&&performance.now()-now.sent>=EVERY?1:0,
  show(){now.show();},
  tell(to,at,count){lines[to].postMessage({job:now.job,bytes:new Uint8Array(engine.memory.buffer,at,count).slice()});},
  next(from){
    while(heard[from][0]?.job<now.job)heard[from].shift(); // from a build that failed
    if(heard[from][0]?.gone)throw Error('another builder failed');
    return heard[from][0]?.bytes.length??-1;
  },
  take(from,at){new Uint8Array(engine.memory.buffer).set(heard[from].shift().bytes,at);},
};
onmessage=async({data:{module:code,lines:ports,me:number,text,known,seed,effort,explore,without=0,flyer,job,best=Infinity}})=>{
  if(code){
    [module,lines,me]=[code,ports,number];heard=lines.map(()=>[]);
    lines.forEach((line,from)=>{if(line)line.onmessage=({data})=>{heard[from].push(data);wake();};});
    return;
  }
  try{
    engine??=(await WebAssembly.instantiate(module,{page})).exports;
    const used=[];
    const put=bytes=>{const pointer=engine.ff_alloc(bytes.length);new Uint8Array(engine.memory.buffer,pointer,bytes.length).set(bytes);used.push([pointer,bytes.length]);return [pointer,bytes.length];};
    const output=()=>new Uint8Array(engine.memory.buffer,engine.gc_ptr(),engine.gc_len()).slice();
    const marks=()=>{
      const flat=new Int32Array(engine.memory.buffer,engine.gc_marks(),4*engine.gc_count()).slice();
      return Array.from({length:flat.length/4},(_,i)=>[...flat.subarray(4*i,4*i+4)]);
    };
    const flyerOf=()=>({bytes:output(),weight:engine.gc_weight(),marks:marks(),
      ...explore&&{text:new TextDecoder().decode(new Uint8Array(engine.memory.buffer,engine.gc_graph_ptr(),engine.gc_graph_len()))}});
    now={job,best,sent:now.sent,show(){
      now.best=engine.gc_weight();now.sent=performance.now();
      postMessage({job,seed,live:true,...flyerOf()});
    }};
    let good=flyer?engine.gc_timing(...put(flyer)):explore?engine.gc_explore(...put(known),without,seed,effort,me,lines.length):engine.gc_build(...put(new TextEncoder().encode(text)),...put(known),seed,effort,me,lines.length);
    for(const one of used)engine.ff_free(...one);
    while(good===2){
      await new Promise(resolve=>{wake=resolve;});
      good=engine.gc_go();
    }
    if(!good)return postMessage({job,seed,error:new TextDecoder().decode(output()),timing:true});
    postMessage({job,seed,...flyer?{marks:marks(),text:new TextDecoder().decode(output())}:flyerOf()});
  }catch(error){
    engine=null;postMessage({job,seed,error:error.message});
    for(const line of lines)line?.postMessage({job,gone:true});
  }
};
