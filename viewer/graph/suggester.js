// Looks for suggestions (suggest.js) off the main thread. A new graph stops the search for the one before: the page starts a new worker.
// The search estimates quickly; what it finds is estimated again as the page does, and kept if that is lighter than `pl`, the page's estimate,
// with the timing for the constructor.
import {suggest} from './suggest.js?v=__GRAPH_HASH__';
import {estimate} from './estimate.js?v=__GRAPH_HASH__';
import {timingText} from './plan.js?v=__GRAPH_HASH__';

onmessage=({data:{key,graph,prefer,budget,pl}})=>{
  const {count,arrows,moves,cycle}=graph,search=suggest(graph,{start:estimate(count,arrows,moves,cycle,{steps:20000,prefer}),prefer,budget});
  for(let next=search.next();!next.done;next=search.next()){
    const {graph:{count,arrows},did,by}=next.value,again=estimate(count,arrows,moves,cycle,{prefer});
    if(again.timing.words&&Math.round(again.pl)<pl)
      postMessage({key,found:{count,arrows,did,by,loads:again.loads,pl:Math.round(again.pl),text:timingText(again.timing,arrows)}});
  }
  postMessage({key,done:true});
};
