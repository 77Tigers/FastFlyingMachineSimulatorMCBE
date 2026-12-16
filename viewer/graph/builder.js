// Builds a flyer for the graph editor off the main thread: it takes some seconds. Gets the timing as text.
const load=async()=>{
  const response=await fetch(new URL('../constructor.wasm?v=__CONSTRUCTOR_HASH__',import.meta.url));
  if(!response.ok)throw Error(`could not load the constructor (${response.status})`);
  return (await WebAssembly.instantiate(await response.arrayBuffer(),{})).instance.exports;
};
onmessage=async({data})=>{
  try{
    const engine=await load(),text=new TextEncoder().encode(data),pointer=engine.ff_alloc(text.length);
    new Uint8Array(engine.memory.buffer,pointer,text.length).set(text);
    const good=engine.gc_build(pointer,text.length);
    const bytes=new Uint8Array(engine.memory.buffer,engine.gc_ptr(),engine.gc_len()).slice();
    postMessage(good?{bytes}:{error:new TextDecoder().decode(bytes)});
  }catch(error){postMessage({error:error.message});}
};
