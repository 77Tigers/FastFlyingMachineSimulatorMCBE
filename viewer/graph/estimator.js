// Estimates flyers for the graph editor off the main thread: the search for the best timing can take a second. First it gets {module: the
// constructor}; every message after that is the whole list of flyers still wanted, in order.
import {instance,estimator,rowsFinder} from './constructor.js?v=__GRAPH_HASH__';

// An error in here that nobody waits for goes to the page.
addEventListener('unhandledrejection',event=>{throw event.reason;});

let queue=[],running=false,estimate=null,rows=null;
function next(){
  if(running||!estimate)return;
  running=true;
  setTimeout(()=>{ // let a newer list come in first
    running=false;
    const job=queue.shift();if(!job)return;
    postMessage({key:job.key});
    const graph=[job.count,job.arrows,job.moves,job.cycle];
    postMessage({key:job.key,result:{...estimate(...graph,{dots:job.dots,avoid:job.avoid,prefer:job.prefer,both:true}),rows:rows(...graph,{dots:job.dots})}});
    next();
  });
}
onmessage=async({data})=>{
  if(data.module){const constructor=await instance(data.module);[estimate,rows]=[estimator(constructor),rowsFinder(constructor)];}else queue=data;
  next();
};
