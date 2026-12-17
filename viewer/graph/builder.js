// Builds a flyer for the graph off the main thread: it takes some seconds. Gets {text: the timing, known: the bytes of a flyer to go
// on from (or none), seed, effort} and answers {bytes, weight, marks} (lower weights are lighter; marks: a block of every segment, from
// the corner of the flyer) or {error}; with `timing` another timing may work. The page runs several of these and takes the lightest.
// {flyer} alone asks for the timing of a flyer: {text, marks}.
let loading=null;
const load=async()=>{
  const response=await fetch(new URL('../constructor.wasm?v=__CONSTRUCTOR_HASH__',import.meta.url));
  if(!response.ok)throw Error(`could not load the constructor (${response.status})`);
  return (await WebAssembly.instantiate(await response.arrayBuffer(),{})).instance.exports;
};
onmessage=async({data:{text,known,seed,effort,flyer,job}})=>{
  try{
    const engine=await (loading??=load()),used=[];
    const put=bytes=>{const pointer=engine.ff_alloc(bytes.length);new Uint8Array(engine.memory.buffer,pointer,bytes.length).set(bytes);used.push([pointer,bytes.length]);return [pointer,bytes.length];};
    const good=flyer?engine.gc_timing(...put(flyer)):engine.gc_build(...put(new TextEncoder().encode(text)),...put(known),seed,effort);
    for(const one of used)engine.ff_free(...one);
    const bytes=new Uint8Array(engine.memory.buffer,engine.gc_ptr(),engine.gc_len()).slice();
    if(!good)return postMessage({job,seed,error:new TextDecoder().decode(bytes),timing:true});
    const flat=new Int32Array(engine.memory.buffer,engine.gc_marks(),3*engine.gc_count()).slice();
    const marks=Array.from({length:flat.length/3},(_,i)=>[...flat.subarray(3*i,3*i+3)]);
    postMessage({job,seed,marks,...flyer?{text:new TextDecoder().decode(bytes)}:{bytes,weight:engine.gc_weight()}});
  }catch(error){loading=null;postMessage({job,seed,error:error.message});}
};
