// Builds a flyer for the graph editor off the main thread: it takes some seconds. Gets the timing as text, the bytes of a
// flyer to go on from (or none), a seed and the effort; the page runs several of these and takes the one with the lowest weight.
// An error with `timing`: another timing may work.
const load=async()=>{
  const response=await fetch(new URL('../constructor.wasm?v=__CONSTRUCTOR_HASH__',import.meta.url));
  if(!response.ok)throw Error(`could not load the constructor (${response.status})`);
  return (await WebAssembly.instantiate(await response.arrayBuffer(),{})).instance.exports;
};
onmessage=async({data:{text,known,seed,effort}})=>{
  try{
    const engine=await load();
    const put=bytes=>{const pointer=engine.ff_alloc(bytes.length);new Uint8Array(engine.memory.buffer,pointer,bytes.length).set(bytes);return [pointer,bytes.length];};
    const good=engine.gc_build(...put(new TextEncoder().encode(text)),...put(known),seed,effort);
    const bytes=new Uint8Array(engine.memory.buffer,engine.gc_ptr(),engine.gc_len()).slice();
    postMessage(good?{bytes,weight:engine.gc_weight()}:{error:new TextDecoder().decode(bytes),timing:true});
  }catch(error){postMessage({error:error.message});}
};
