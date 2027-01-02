// Looks for suggestions (suggest.js) off the main thread. A new graph stops the search for the one before: the page starts a new worker.
// The search estimates quickly; what it finds is estimated again as the page does, and kept if that is lighter than `pl`, the page's estimate,
// with the timing for the constructor (`module`).
import {suggest} from './suggest.js?v=__GRAPH_HASH__';
import {instance,estimator} from './constructor.js?v=__GRAPH_HASH__';

// An error in here that nobody waits for goes to the page.
addEventListener('unhandledrejection',event=>{throw event.reason;});

onmessage=async({data:{module,key,graph,prefer,budget,pl}})=>{
  const estimate=estimator(await instance(module));
  for(const {graph:{count,arrows,moves,cycle},did,by} of suggest(graph,{estimate,prefer,budget})){
    const again=estimate(count,arrows,moves,cycle,{prefer,dots:graph.dots});
    if(again.timing.words&&Math.round(again.pl)<pl)postMessage({key,found:{count,arrows,did,by,loads:again.loads,pl:Math.round(again.pl),expected:again.expected,text:again.timing.text}});
  }
  postMessage({key,done:true});
};
