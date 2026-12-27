// The simulator (src/wasm.rs) for the page and for the figures of the paper.
let wasm;
const utf8 = new TextDecoder();
export async function loadWasm(url) {
  const response = await fetch(url);
  if (!response.ok) throw Error(`Could not load simulation engine (${response.status})`);
  const {instance,module} = await WebAssembly.instantiate(await response.arrayBuffer(), {});
  wasm = instance.exports;
  return module;
}
/** One tick of a flyer (or none), as bytes; `shift` is how far the new file lies from the old one. */
export function runEngine(input,tick=0,simulate=false,detailed=false) {
  const bytes = input instanceof Uint8Array ? input : new Uint8Array(input);
  const pointer = wasm.ff_alloc(bytes.length);
  new Uint8Array(wasm.memory.buffer,pointer,bytes.length).set(bytes);
  const ok = wasm.ff_run(pointer,bytes.length,tick,Number(simulate),Number(detailed));
  wasm.ff_free(pointer,bytes.length);
  const copy = (ptr,len) => new Uint8Array(wasm.memory.buffer,ptr,len).slice();
  if (!ok) throw Error(utf8.decode(copy(wasm.ff_error_ptr(),wasm.ff_error_len())));
  const traceLength=wasm.ff_trace_len();
  return {bytes:copy(wasm.ff_flyer_ptr(),wasm.ff_flyer_len()),
    trace:traceLength?JSON.parse(utf8.decode(copy(wasm.ff_trace_ptr(),traceLength))):null,
    shift:[Number(wasm.ff_shift_x()),Number(wasm.ff_shift_y()),Number(wasm.ff_shift_z())]};
}
export function shiftTrace(data,origin) {
  const move=pos=>{if(pos)for(let i=0;i<3;i++)pos[i]+=origin[i];};
  const movePairs=pairs=>pairs?.forEach(([a])=>move(a));
  const moveOwners=owners=>owners?.forEach(([a,b])=>{move(a);move(b);});
  const moveLinks=links=>links?.forEach(([a,b])=>{move(a);move(b);});
  const moveChunks=chunks=>chunks?.forEach(chunk=>{chunk[0]+=origin[0]/16;chunk[1]+=origin[2]/16;});
  data.initial.forEach(move);moveOwners(data.initial_owners);movePairs(data.initial_arms);
  for(const step of data.steps){
    step.changes.forEach(move);moveOwners(step.owners);movePairs(step.arms);
    moveChunks(step.chunk_order);moveChunks(step.active_chunk?[step.active_chunk]:[]);
    move(step.active_piston);
    if(step.movement){step.movement.sources.forEach(move);step.movement.destinations.forEach(move);moveLinks(step.movement.links);moveLinks(step.movement.ignored);move(step.movement.failure?.pos);}
  }
  return data;
}
