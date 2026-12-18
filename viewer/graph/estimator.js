// Estimates flyers for the graph editor off the main thread: the search for the best timing
// can take a second. Every message is the whole list of flyers still wanted, in order.
import {estimate} from './estimate.js?v=__GRAPH_HASH__';

let queue=[],running=false;
function next(){
  if(running)return;
  running=true;
  setTimeout(()=>{ // let a newer list come in first
    running=false;
    const job=queue.shift();if(!job)return;
    postMessage({key:job.key});
    postMessage({key:job.key,result:estimate(job.count,job.arrows,job.moves,job.cycle,{avoid:job.avoid,prefer:job.prefer})});
    next();
  });
}
onmessage=({data})=>{queue=data;next();};
