// Runs the analysis off the main thread, with its own copy of the simulator. One
// worker serves the whole page; a new request cancels the one before it.
import {analyse} from './analyse.js?v=__GRAPH_HASH__';

let engine=null,latest=0;
const copy=(pointer,length)=>new Uint8Array(engine.memory.buffer,pointer,length).slice();
function step(input,tick){
  const pointer=engine.ff_alloc(input.length);
  new Uint8Array(engine.memory.buffer,pointer,input.length).set(input);
  const ok=engine.ff_run(pointer,input.length,tick,1,0);
  engine.ff_free(pointer,input.length);
  if(!ok)throw Error(new TextDecoder().decode(copy(engine.ff_error_ptr(),engine.ff_error_len())));
  return {bytes:copy(engine.ff_flyer_ptr(),engine.ff_flyer_len()),
    shift:[Number(engine.ff_shift_x()),Number(engine.ff_shift_y()),Number(engine.ff_shift_z())]};
}

onmessage=async({data:{job,module,bytes}})=>{
  latest=job;
  const report=message=>{if(job===latest)postMessage({job,...message});};
  try{
    engine||=(await WebAssembly.instantiate(module,{})).exports;
    await analyse(bytes,step,report,{cancelled:()=>job!==latest});
  }catch(error){report({error:error.message});}
};
