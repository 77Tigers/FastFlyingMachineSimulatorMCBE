// Builds a flyer for the graph off the main thread: it can take a while. Gets {text: the timing, known: the bytes of a flyer to go
// on from (or none), seed, effort, best: the weight of the lightest flyer so far} and answers {bytes, weight, marks} (lower weights are
// lighter; marks: a block of every segment, from the corner of the flyer) or {error}; with `timing` another timing may work. The page runs
// several of these and takes the lightest. On the way it sends flyers that are lighter than `best` with {live}, at most one per second.
// {flyer} alone asks for the timing of a flyer: {text, marks}.
const EVERY=1000;
let loading=null,now={best:Infinity,sent:-EVERY,show(){}}; // what is being built
const page={
  wants:weight=>weight<now.best-1e-9&&performance.now()-now.sent>=EVERY?1:0,
  show(){now.show();},
};
const load=async()=>{
  const response=await fetch(new URL('../constructor.wasm?v=__CONSTRUCTOR_HASH__',import.meta.url));
  if(!response.ok)throw Error(`could not load the constructor (${response.status})`);
  return (await WebAssembly.instantiate(await response.arrayBuffer(),{page})).instance.exports;
};
onmessage=async({data:{text,known,seed,effort,flyer,job,best=Infinity}})=>{
  try{
    const engine=await (loading??=load()),used=[];
    const put=bytes=>{const pointer=engine.ff_alloc(bytes.length);new Uint8Array(engine.memory.buffer,pointer,bytes.length).set(bytes);used.push([pointer,bytes.length]);return [pointer,bytes.length];};
    const output=()=>new Uint8Array(engine.memory.buffer,engine.gc_ptr(),engine.gc_len()).slice();
    const marks=()=>{
      const flat=new Int32Array(engine.memory.buffer,engine.gc_marks(),3*engine.gc_count()).slice();
      return Array.from({length:flat.length/3},(_,i)=>[...flat.subarray(3*i,3*i+3)]);
    };
    now={best,sent:now.sent,show(){
      now.best=engine.gc_weight();now.sent=performance.now();
      postMessage({job,seed,live:true,bytes:output(),weight:now.best,marks:marks()});
    }};
    const good=flyer?engine.gc_timing(...put(flyer)):engine.gc_build(...put(new TextEncoder().encode(text)),...put(known),seed,effort);
    for(const one of used)engine.ff_free(...one);
    if(!good)return postMessage({job,seed,error:new TextDecoder().decode(output()),timing:true});
    postMessage({job,seed,marks:marks(),...flyer?{text:new TextDecoder().decode(output())}:{bytes:output(),weight:engine.gc_weight()}});
  }catch(error){loading=null;postMessage({job,seed,error:error.message});}
};
