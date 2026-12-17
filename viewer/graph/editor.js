// The graph editor page: draw a carry graph and see the push limit it would need.
import {el,R,curve,strokeWidth,arrowHeads,layout,rounded,distance} from './view.js?v=__GRAPH_HASH__';
import {flyersOf,usualCycle} from './estimate.js?v=__GRAPH_HASH__';
import {read,write} from './text.js?v=__GRAPH_HASH__';
import {bodyName} from './blocks.js?v=__GRAPH_HASH__';
import {timingText} from './plan.js?v=__GRAPH_HASH__';
import {parseFlyer} from '../flyer-io.js?v=__IO_HASH__';

const $=id=>document.getElementById(id),board=$('board');
const SPACING=125,SAVED='fastflyer-graph-editor';
let graph={nodes:[],arrows:[],cycle:null}; // arrows name their segments
let selection=new Set(),hover=null,results=null;
let undone=[],done=[]; // graphs, oldest first
const view={x:0,y:0,scale:1};
let mouse=null,press=null; // mouse: where it is on the board, null when away

const nodeNamed=name=>graph.nodes.find(node=>node.name===name);
const copyOf=({nodes,arrows,cycle})=>({nodes:nodes.map(node=>({...node})),arrows:arrows.map(arrow=>({...arrow})),cycle});
const remember=()=>{done.push(copyOf(graph));if(done.length>1000)done.shift();undone=[];};
const sameArrow=a=>b=>a.src===b.src&&a.dst===b.dst&&a.kind===b.kind;

// ---- Changing the graph. Every function here calls changed() once, and remember() before it.
function changed(){
  const names=new Set(graph.nodes.map(node=>node.name));
  selection=new Set([...selection].filter(name=>names.has(name)));
  update();
  if(shape()!==builtShape){stopBuilding();showBuilt(null);if($('auto').checked)soon=setTimeout(start,500,false,true);}
  try{localStorage.setItem(SAVED,write(graph));}catch{/* Storage is optional. */}
  aim();showFacts();draw();
}
function freeName(){
  const used=new Set(graph.nodes.map(node=>node.name));
  for(let i=0;;i++)if(!used.has(bodyName(i)))return bodyName(i);
}
function addNode([x,y]){
  const node={name:freeName(),x,y};
  graph.nodes.push(node);return node.name;
}
/** One more push or pull of `dst` by each source. */
function connect(sources,dst,kind){
  for(const src of sources)if(src!==dst){
    const arrow={src,dst,kind,moves:1},old=graph.arrows.find(sameArrow(arrow));
    if(old)old.moves++;else graph.arrows.push(arrow);
  }
}
/** Shift+click: arrows from everything selected to `name`, or to a new segment. */
function extend(name,kind){
  const from=[...selection];
  if(name&&!from.some(src=>src!==name)){selection=new Set([name]);draw();return;}
  remember();
  name??=addNode(toGraph(mouse));
  connect(from,name,kind);
  if(from.length<2)selection=new Set([name]); // so that further clicks make a chain
  changed();
}
function remove(names,arrow){
  if(!names.size&&!arrow)return;
  remember();
  graph.nodes=graph.nodes.filter(node=>!names.has(node.name));
  graph.arrows=graph.arrows.filter(other=>other!==arrow&&!names.has(other.src)&&!names.has(other.dst));
  changed();
}
function setMoves(arrow,moves){
  if(moves<=0)return remove(new Set(),arrow);
  remember();arrow.moves=moves;changed();
}
function flip(arrow){
  remember();
  arrow.kind=arrow.kind==='push'?'pull':'push';
  const twin=graph.arrows.find(other=>other!==arrow&&sameArrow(arrow)(other));
  if(twin){arrow.moves+=twin.moves;graph.arrows=graph.arrows.filter(other=>other!==twin);}
  changed();
}
function step(from,to){
  if(!from.length)return;
  to.push(copyOf(graph));graph=from.pop();$('cycle').value=graph.cycle??'';changed();
}
const undo=()=>step(done,undone),redo=()=>step(undone,done);

// ---- Copy and paste
const part=names=>({nodes:graph.nodes.filter(node=>names.has(node.name)),
  arrows:graph.arrows.filter(({src,dst})=>names.has(src)&&names.has(dst)),cycle:graph.cycle});
function paste(text,at){
  let added;
  try{added=read(text);}catch(error){note(error.message);return;}
  if(!added.nodes.length)return;
  if(!added.placed)arrange(added);
  remember();
  const first=!graph.nodes.length,[left,top,right,bottom]=bounds(added.nodes);
  const dx=at[0]-(left+right)/2,dy=at[1]-(top+bottom)/2,names=new Map();
  for(const node of added.nodes){
    const taken=nodeNamed(node.name),name=taken?freeName():node.name;names.set(node.name,name);
    graph.nodes.push({name,x:node.x+dx,y:node.y+dy});
  }
  for(const arrow of added.arrows)graph.arrows.push({...arrow,src:names.get(arrow.src),dst:names.get(arrow.dst)});
  if(first){graph.cycle=added.cycle;$('cycle').value=graph.cycle??'';}
  selection=new Set(names.values());changed();
  if(first)fit();
}
const typing=()=>document.activeElement?.tagName==='INPUT';
function copySelected(event){
  if(typing())return false;
  event.preventDefault();
  if(!selection.size){note('Select something first: Shift+drag around it, or Ctrl+A');return false;}
  event.clipboardData.setData('text/plain',write(part(selection)));return true;
}
document.addEventListener('copy',copySelected);
document.addEventListener('cut',event=>{if(copySelected(event))remove(new Set(selection));});
document.addEventListener('paste',event=>{
  if(typing())return;
  event.preventDefault();
  paste(event.clipboardData.getData('text/plain'),toGraph(mouse||[board.clientWidth/2,board.clientHeight/2]));
});

// ---- Estimate, in a worker
const known=new Map(); // estimates by flyer, the most recently used last
let estimator=null,working=null,waiting=0;
const avoid=new Map(); // per flyer the timings that could not be built
const arrowKey=({src,dst,kind})=>`${src} ${kind} ${dst}`;
function startEstimator(){
  estimator=new Worker(new URL('./estimator.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
  estimator.onmessage=({data:{key,result}})=>{
    if(!result){working=key;return;}
    working=null;known.set(key,result);
    while(known.size>100)known.delete(known.keys().next().value);
    update();showFacts();draw();
  };
}
/** Estimate these flyers, dropping any other that the worker is busy with. */
function ask(jobs){
  if(working&&!jobs.some(job=>job.key===working)){estimator.terminate();estimator=null;working=null;}
  if(!estimator)startEstimator();
  estimator.postMessage(jobs.filter(job=>job.key!==working));
}
/** New results when every flyer is known; else the old ones stay a moment, then wait greyed. */
function update(){
  const next=measure(),jobs=next.flyers.filter(flyer=>flyer.pending).map(flyer=>flyer.job);
  clearTimeout(waiting);
  if(!jobs.length||!results){results=next;}
  if(jobs.length){
    ask(jobs);
    waiting=setTimeout(()=>{results=measure();showFacts();draw();},150);
  }
}
/** {flyers: left to right, byName, byArrow: the flyer of every segment and arrow, and its
 * place in that flyer, or the last known one while it waits}. */
function measure(){
  const index=new Map(graph.nodes.map((node,i)=>[node.name,i])),byName=new Map(),byArrow=new Map();
  const arrows=graph.arrows.map(arrow=>({...arrow,src:index.get(arrow.src),dst:index.get(arrow.dst)}));
  const flyers=flyersOf(graph.nodes.length,arrows).filter(flyer=>flyer.moves).map(flyer=>{
    const cycle=graph.cycle??usualCycle(flyer.moves),key=JSON.stringify([flyer.nodes.length,flyer.arrows,cycle]),got=known.get(key);
    if(got){known.delete(key);known.set(key,got);}
    const job={key,count:flyer.nodes.length,arrows:flyer.arrows,moves:flyer.moves,cycle,avoid:avoid.get(key)??[]};
    const result={...flyer,cycle,job,...got??{pending:true}};
    result.x=Math.min(...flyer.nodes.map(i=>graph.nodes[i].x));
    const name=i=>graph.nodes[i].name,last=(map,key)=>({...results?.[map].get(key),waiting:true});
    flyer.nodes.forEach((i,at)=>byName.set(name(i),got?{flyer:result,at}:last('byName',name(i))));
    flyer.from.forEach((i,at)=>{const key=arrowKey(graph.arrows[i]);byArrow.set(key,got?{flyer:result,at}:last('byArrow',key));});
    return result;
  }).sort((a,b)=>a.x-b.x);
  return {flyers,byName,byArrow};
}
function showFacts(){
  const {flyers}=results,warnings=new Set(),list=values=>values.join(' · ')||'—';
  let wrong=0;
  const limits=flyers.map(({moves,cycle,got,loads,timing,open,pl,pending})=>{
    wrong+=got.filter(value=>moves-value>.05).length;
    if(pending)return '…';
    const possible=cycle>2*moves&&loads;
    // Resting one slot at a time takes pistons that hop between segments, which cost more.
    const tight=possible&&cycle<2*moves+4;
    const untimed=possible&&(timing.reason==='timing'||timing.reason==='power'),never=untimed&&timing.complete;
    if(!possible)warnings.add('cycle too short');else if(never)warnings.add('no timing works');
    else if(untimed)warnings.add('no timing found yet');else if(tight)warnings.add('short rests');
    if(open.size)warnings.add('dashed loops do not close');
    return !possible||never?'—':`${timing.words&&!timing.complete?'≤':''}${Math.round(pl)}${tight?'+':''}`;
  });
  if(wrong)warnings.add(`${wrong} segment${wrong>1?'s':''} short of moves`);
  $('pl').textContent=list(limits);
  $('speed').textContent=flyers.length?`${list(flyers.map(({moves,cycle})=>Number((10*moves/cycle).toFixed(2))))} bps`:'—';
  $('moves').textContent=list(flyers.map(({moves})=>rounded(moves)));
  $('cycle').placeholder=flyers.map(({moves})=>usualCycle(moves)).join(' · ')||'auto';
  $('warning-box').hidden=!warnings.size;$('warning').textContent=[...warnings].join(' · ');
  $('undo').disabled=!done.length;$('empty').hidden=!!graph.nodes.length;
}
let noteTimer=0;
function note(message){
  $('note').textContent=message;$('note').hidden=false;
  clearTimeout(noteTimer);noteTimer=setTimeout(()=>{$('note').hidden=true;},3500);
}

// ---- Build a flyer: several workers with other random numbers, the lightest flyer wins. Any change to the graph stops them.
const SEEDS=8,EFFORTS=[['Low',.25],['Medium',1],['High',4],['Extra high',16]],BUILD='fastflyer-graph-build';
let builders=[],soon=0,builtShape=''; // the graph that the shown or coming flyer is for
let last=null,presses=0; // the last flyer: {bytes, weight, text, shape}, and how often it was improved
const shape=()=>JSON.stringify([graph.arrows,graph.cycle]);
function stopBuilding(){
  clearTimeout(soon);builders.forEach(one=>one.terminate());builders=[];
  $('build').textContent='Build';$('improve').disabled=!last;
}
const say=(...parts)=>{$('built').replaceChildren(...parts);$('built').hidden=false;};
/** The flyer with a selected segment, or the first one. */
const chosen=()=>results.flyers.find(flyer=>flyer.nodes.some(i=>selection.has(graph.nodes[i].name)))??results.flyers[0];
/** Shows this flyer, or nothing. */
function showBuilt(flyer,remark=''){
  builtShape=flyer?shape():'';$('built').hidden=!flyer;$('built-pl').textContent='—';
  if(!flyer)return;
  const {bytes}=flyer,pl=parseFlyer(bytes).pushLimit,name=`Graph flyer PL ${pl}`,file=URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'}));
  const link=(text,href,more)=>Object.assign(document.createElement('a'),{textContent:text,href,...more});
  $('built-pl').textContent=pl;
  say(name+remark,link('Open in viewer',`../#flyer=${encodeURIComponent(name)}|${btoa(String.fromCharCode(...bytes))}`,{target:'_blank'}),link('Download',file,{download:`${name}.flyer`}));
}
/** Builds the graph as it is now. `improve`: goes on from the last flyer; `quiet`: says nothing if the graph is not finished yet. */
function start(improve=false,quiet=false){
  stopBuilding();
  const flyer=chosen();
  const stop=why=>{showBuilt(null);if(!quiet)say(why);};
  if(!flyer)return stop('Draw a graph first');
  if(flyer.pending){
    stop('Looking for a timing…');builtShape=shape();$('build').textContent='Stop';
    soon=setTimeout(start,200,improve,quiet);return;
  }
  if(flyer.got.some(value=>value!==flyer.moves))return stop('Every segment needs the same number of moves');
  if(!flyer.timing.words)return stop(flyer.timing.complete?'This graph has no timing that works':'No timing found for this graph');
  const text=timingText(flyer.timing,flyer.arrows);
  const old=improve&&last?.text===text?last:null,from=improve&&last?last.bytes:new Uint8Array();
  presses=improve?presses+1:0;
  builtShape=shape();$('build').textContent='Stop';$('improve').disabled=true;$('built-pl').textContent='…';say(improve?'Improving…':'Building…');
  const found=[];
  const finish=()=>{
    const best=found.filter(one=>one.bytes).sort((a,b)=>a.weight-b.weight)[0],better=best&&(!old||best.weight<old.weight);
    if(better)last={...best,text,shape:shape()};
    stopBuilding();
    if(better)showBuilt(last,old?' · lighter':'');else if(old)showBuilt(old,' · nothing lighter found');
    else if(found.every(one=>one.timing)&&flyer.job.avoid.length<5){ // try the next best timing
      avoid.set(flyer.job.key,[...flyer.job.avoid,flyer.timing.words]);known.delete(flyer.job.key);
      update();results=measure();showFacts();start(improve,quiet);
    }else{showBuilt(null);say(`Cannot build this: ${found[0].error}`);}
  };
  builders=Array.from({length:SEEDS},(_,seed)=>{
    const one=new Worker(new URL('./builder.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
    one.onerror=()=>{stopBuilding();showBuilt(null);say('The constructor failed');};
    one.onmessage=({data})=>{found[seed]=data;if(found.filter(Boolean).length===SEEDS)finish();};
    one.postMessage({text,known:from,seed:presses*SEEDS+seed,effort:EFFORTS[$('effort').value][1]});
    return one;
  });
}
const building=()=>$('build').textContent==='Stop';
function settings(){
  $('effort-name').textContent=EFFORTS[$('effort').value][0];
  try{localStorage.setItem(BUILD,JSON.stringify({effort:$('effort').value,auto:$('auto').checked}));}catch{/* Storage is optional. */}
}

// ---- Where things are
const toGraph=([x,y])=>[(x-view.x)/view.scale,(y-view.y)/view.scale];
const bounds=nodes=>[Math.min(...nodes.map(node=>node.x)),Math.min(...nodes.map(node=>node.y)),
  Math.max(...nodes.map(node=>node.x)),Math.max(...nodes.map(node=>node.y))];
/** Each arrow with its line. */
function lines(){
  const at=new Map(graph.nodes.map(node=>[node.name,[node.x,node.y]])),used=new Map();
  return graph.arrows.map(arrow=>{
    const pair=`${arrow.src}>${arrow.dst}`,nth=used.get(pair)||0;used.set(pair,nth+1);
    return {arrow,line:curve(at.get(arrow.src),at.get(arrow.dst),nth)};
  });
}
function under(point){
  const at=toGraph(point),node=[...graph.nodes].reverse().find(({x,y})=>distance(at,[x,y])<=R+4);
  if(node)return {node:node.name};
  let best=null,nearest=Math.max(9,9/view.scale);
  for(const {arrow,line} of lines())for(let t=0;t<=1;t+=.04){
    const d=distance(at,line.at(t))-(Math.abs(t-.5)<.03?5:0);if(d<nearest){nearest=d;best=arrow;}
  }
  return best&&{arrow:best};
}
function aim(){hover=mouse&&!press?.mode?under(mouse):null;}
function arrange(target){
  if(target.nodes.length<2)return;
  const index=new Map(target.nodes.map((node,i)=>[node.name,i]));
  const points=layout(target.nodes.map(({x,y})=>({z:x,y:-y})),target.arrows.map(arrow=>({...arrow,src:index.get(arrow.src),dst:index.get(arrow.dst)})),true);
  target.nodes.forEach((node,i)=>{[node.x,node.y]=points[i].map(value=>value*SPACING);});
}
function fit(){
  if(!graph.nodes.length)return;
  const [left,top,right,bottom]=bounds(graph.nodes),w=board.clientWidth,h=board.clientHeight-50; // above the hint
  const scale=Math.min(1.25,(w-60)/(right-left+3*R),(h-30)/(bottom-top+4*R));
  Object.assign(view,{scale,x:w/2-scale*(left+right)/2,y:h/2+5-scale*(top+bottom)/2});draw();
}
function tidy(){
  if(graph.nodes.length<2)return;
  const from=copyOf(graph).nodes;
  remember();arrange(graph);const to=copyOf(graph).nodes,nodes=graph.nodes;
  changed();fit();
  const start=performance.now();
  (function glide(){ // unless something else happens first
    if(graph.nodes!==nodes||press)return place(1);
    const t=Math.min(1,(performance.now()-start)/220);place(t*(2-t));
    if(t<1)requestAnimationFrame(glide);
  })();
  function place(t){
    if(graph.nodes!==nodes)return;
    nodes.forEach((node,i)=>{if(to[i]){node.x=from[i].x+(to[i].x-from[i].x)*t;node.y=from[i].y+(to[i].y-from[i].y)*t;}});draw();
  }
}

// ---- Drawing, at most once per frame
let frame=0;
function draw(){frame||=requestAnimationFrame(()=>{frame=0;paint();});}
const hints={
  away:'',
  board:'Click: segment · Shift+click: segment with an arrow to it · Drag: pan · Shift+drag: select · Scroll: zoom',
  node:'Drag: push arrow · S+drag or right-drag: pull arrow · Shift+click: arrow from the selected one · Shift+drag: move · Right-click: delete',
  arrow:'Click: one more · Right-click: one less · F: push ↔ pull · Q: delete',
  selected:'Drag one: move all · Shift+click another: arrows from all · Ctrl+C, Ctrl+V · Q: delete',
};
function paint(){
  board.replaceChildren();arrowHeads(board);
  const {x,y,scale}=view;
  const layer=el('g',{transform:`translate(${x} ${y}) scale(${scale})`},board),labels=el('g');
  const target=press?.mode==='arrow'?press.over:null;
  lines().forEach(({arrow,line})=>{
    const {flyer,at,waiting}=results.byArrow.get(arrowKey(arrow))??{};
    const state=`${flyer?.open?.has(at)?' open':''}${waiting?' waiting':''}${hover?.arrow===arrow?' hover':''}`,[a,b]=line.at(.5);
    el('path',{d:line.d,class:`arrow ${arrow.kind}${state}`,'stroke-width':strokeWidth(arrow.moves),'marker-end':`url(#arrow-${arrow.kind})`},layer);
    el('text',{x:a,y:b+4,class:'count'},labels).textContent=rounded(arrow.moves);
  });
  if(press?.mode==='arrow'){
    const from=nodeNamed(press.item.node),to=target&&nodeNamed(target),end=to?[to.x,to.y]:toGraph(mouse);
    if(distance([from.x,from.y],end)>R+6){
      const d=to?curve([from.x,from.y],end).d:`M${from.x},${from.y} L${end}`;
      el('path',{d,class:`arrow draft ${press.kind}`,'marker-end':`url(#arrow-${press.kind})`},layer);
    }
  }
  graph.nodes.forEach(node=>{
    const {flyer={},at:i,waiting}=results.byName.get(node.name)??{},{moves,got,loads,extra,parts,timing}=flyer;
    const marks=[selection.has(node.name)&&'selected',(hover?.node===node.name||target===node.name)&&'hover',
      loads&&loads[i]>Math.max(...loads)-1e-6&&'heaviest',waiting&&'waiting'].filter(Boolean).join(' ');
    const group=el('g',{class:`body ${marks}`},layer);
    el('circle',{cx:node.x,cy:node.y,r:R},group);
    el('text',{x:node.x,y:node.y+(loads?-1:5),class:'name'},group).textContent=node.name;
    if(!loads)return;
    el('text',{x:node.x,y:node.y+12,class:'load'},group).textContent=Math.round(loads[i]);
    const word=timing.words?.[i],short=moves-got[i]>.05,{glue,redstone,power,pistons}=parts[i],bridge=loads[i]-glue-redstone-power-pistons;
    word?.forEach((go,t)=>{ // when it moves: the cycle from left to right
      const wide=2*R/word.length;el('rect',{x:node.x-R+t*wide,y:node.y+R+5,width:go?2*wide:wide,height:3,class:go||word.at(t-1)?'move':'rest'},group);
    });
    const text=short?`${rounded(got[i])} of ${rounded(moves)} moves`
      :hover?.node===node.name?[`${glue+bridge} glue`,`${redstone+power} power`,`${pistons} pistons`,...extra[i]?[`length ${extra[i]+1}`]:[]].join(' · ')
      :extra[i]?`length ${extra[i]+1}`:'';
    if(text)el('text',{x:node.x,y:node.y+R+(word?21:15),class:`below${short?' warning':''}`},labels).textContent=text;
  });
  layer.append(labels);
  if(press?.mode==='box'){
    const [a,b]=press.from,[c,d]=mouse;
    el('rect',{x:Math.min(a,c),y:Math.min(b,d),width:Math.abs(c-a),height:Math.abs(d-b),class:'box'},board);
  }
  board.setAttribute('class',[hover?.node&&'aim-node',hover?.arrow&&'aim-arrow',press?.mode==='pan'&&'panning',press?.mode==='move'&&'moving'].filter(Boolean).join(' '));
  $('hint').textContent=hints[!mouse||!graph.nodes.length?'away':selection.size>1&&!hover?.arrow?'selected':hover?.node?'node':hover?.arrow?'arrow':'board'];
}

// ---- Mouse. Arrows pull with the right button, or while S (sticky) is held.
let sticky=false;
const kindOf=button=>button===2||sticky?'pull':'push';
const place=event=>{const box=board.getBoundingClientRect();return [event.clientX-box.left,event.clientY-box.top];};
board.addEventListener('pointerdown',event=>{
  if(press)return;
  mouse=place(event);
  press={button:event.button,id:event.pointerId,from:mouse,item:under(mouse)||{},shift:event.shiftKey,add:event.ctrlKey||event.metaKey,mode:null};
  board.setPointerCapture(event.pointerId);
});
board.addEventListener('mousedown',event=>{if(event.button===1)event.preventDefault();}); // no autoscroll
board.addEventListener('contextmenu',event=>event.preventDefault());
function startDrag(){
  const {button,item,shift,add}=press;
  if(button===1||(!item.node&&(button===2||!(shift||add)))){press.mode='pan';press.view={...view};}
  else if(!item.node){press.mode='box';press.before=add?new Set(selection):new Set();}
  else if(button===0&&(shift||(selection.size>1&&selection.has(item.node)))){
    press.mode='move';remember();
    const names=selection.has(item.node)?selection:new Set([item.node]);
    press.moving=graph.nodes.filter(node=>names.has(node.name)).map(node=>({node,x:node.x,y:node.y}));
  }else{press.mode='arrow';press.kind=kindOf(button);}
}
board.addEventListener('pointermove',event=>{
  mouse=place(event);
  if(!press){
    const old=hover;aim();
    if(old?.node!==hover?.node||old?.arrow!==hover?.arrow||!$('hint').textContent)draw();
    return;
  }
  const dx=mouse[0]-press.from[0],dy=mouse[1]-press.from[1];
  if(!press.mode){if(Math.hypot(dx,dy)<5)return;startDrag();hover=null;}
  if(press.mode==='pan')Object.assign(view,{x:press.view.x+dx,y:press.view.y+dy});
  else if(press.mode==='box'){
    const [a,b]=toGraph(press.from),[c,d]=toGraph(mouse),inside=(value,from,to)=>value>=Math.min(from,to)&&value<=Math.max(from,to);
    selection=new Set([...press.before,...graph.nodes.filter(({x,y})=>inside(x,a,c)&&inside(y,b,d)).map(node=>node.name)]);
  }else if(press.mode==='move'){
    for(const {node,x,y} of press.moving){node.x=x+dx/view.scale;node.y=y+dy/view.scale;}
  }else{const over=under(mouse)?.node;press.over=over===press.item.node?null:over;}
  draw();
});
function click({button,item,shift,add}){
  const kind=kindOf(button);
  if(button===1)return;
  if(item.arrow&&!add&&!shift){
    return setMoves(item.arrow,item.arrow.moves+(button===2?-1:1));
  }
  if(shift)return extend(item.node,kind);
  if(button===2)return item.node&&remove(new Set([item.node]));
  if(item.node){
    if(!add)selection=new Set([item.node]);
    else if(!selection.delete(item.node))selection.add(item.node);
  }else if(selection.size>1||add)selection=new Set(); // first let go of the group
  else{remember();selection=new Set([addNode(toGraph(mouse))]);return changed();}
  draw();
}
board.addEventListener('pointerup',event=>{
  if(!press)return;
  mouse=place(event);
  const ended=press;press=null;
  if(!ended.mode)click(ended);
  else if(ended.mode==='arrow'&&ended.over){remember();connect([ended.item.node],ended.over,ended.kind);changed();}
  else if(ended.mode==='move')changed();
  aim();draw();
});
function cancel(){
  if(!press)return false;
  const {mode,moving,before}=press;press=null;
  if(mode==='move'){for(const {node,x,y} of moving){node.x=x;node.y=y;}done.pop();}
  if(mode==='box')selection=before;
  aim();draw();return true;
}
board.addEventListener('pointercancel',cancel);
board.addEventListener('pointerleave',()=>{if(!press){mouse=null;aim();draw();}});
board.addEventListener('wheel',event=>{
  event.preventDefault();
  mouse=place(event);
  const pixels=event.deltaY*(event.deltaMode===1?16:event.deltaMode===2?board.clientHeight:1);
  const scale=Math.max(.15,Math.min(4,view.scale*Math.exp(-pixels*(event.ctrlKey?.01:.0015)))),ratio=scale/view.scale;
  Object.assign(view,{scale,x:mouse[0]-(mouse[0]-view.x)*ratio,y:mouse[1]-(mouse[1]-view.y)*ratio});aim();draw();
},{passive:false});

// ---- Keys act on what the mouse points at, as in an inventory.
function dropHovered(){
  if(hover?.arrow)remove(new Set(),hover.arrow);
  else if(hover?.node&&!selection.has(hover.node))remove(new Set([hover.node]));
  else remove(new Set(selection));
}
function holdSticky(held){
  if(sticky===held)return;
  sticky=held;
  if(press?.mode==='arrow'){press.kind=kindOf(press.button);draw();}
}
document.addEventListener('keyup',event=>{if(event.key.toLowerCase()==='s')holdSticky(false);});
window.addEventListener('blur',()=>holdSticky(false));
const keys={q:dropHovered,delete:dropHovered,backspace:dropHovered,f:()=>{if(hover?.arrow)flip(hover.arrow);},
  z:undo,y:redo,t:tidy,escape:()=>{if(!cancel()){selection=new Set();draw();}}};
document.addEventListener('keydown',event=>{
  if(typing()){if(event.key==='Enter'||event.key==='Escape')document.activeElement.blur();return;}
  const key=event.key.toLowerCase();
  if(key==='s'&&!event.ctrlKey&&!event.metaKey&&!event.altKey)return holdSticky(true);
  if(press&&key!=='escape')return;
  if(event.ctrlKey||event.metaKey){
    if(key==='a'){event.preventDefault();selection=new Set(graph.nodes.map(node=>node.name));draw();}
    else if(key==='z'||key==='y'){event.preventDefault();if(key==='y'||event.shiftKey)redo();else undo();}
  }else if(event.altKey)return;
  else if(keys[key]){event.preventDefault();keys[key]();}
});
$('build').onclick=()=>{if(building()){stopBuilding();showBuilt(last?.shape===shape()?last:null);}else start();$('build').blur();};
$('improve').onclick=()=>{start(true);$('improve').blur();};
$('effort').oninput=settings;
$('effort').onchange=()=>{$('effort').blur();if($('auto').checked)start();};
$('auto').onchange=()=>{settings();$('auto').blur();if($('auto').checked)start();};
$('undo').onclick=()=>{undo();$('undo').blur();};
$('tidy').onclick=()=>{tidy();$('tidy').blur();};
let cycleChanged=false; // one undo step per visit to the field
$('cycle').onfocus=()=>{cycleChanged=false;};
$('cycle').oninput=()=>{
  const value=$('cycle').valueAsNumber,cycle=value>0?value:null;
  if(cycle===graph.cycle)return;
  if(!cycleChanged)remember();
  cycleChanged=true;graph.cycle=cycle;changed();
};
$('cycle').onkeydown=event=>{ // step from the usual cycle, not from 0
  if(!$('cycle').value&&/^Arrow(Up|Down)$/.test(event.key))$('cycle').value=results.flyers[0]?.cycle??'';
};
new ResizeObserver(draw).observe(board);

// ---- Start with the graph in the link, else the one from last time.
try{const {effort,auto}=JSON.parse(localStorage.getItem(BUILD));$('effort').value=effort;$('auto').checked=auto;}catch{/* Medium, by hand. */}
settings();
let saved=null;
try{saved=localStorage.getItem(SAVED);}catch{/* Storage is optional. */}
try{if(saved)graph=read(saved);}catch{/* Start empty. */}
function openLink(){
  if(location.hash.length<2)return;
  try{
    const linked=read(decodeURIComponent(location.hash.slice(1)));
    if(!linked.placed)arrange(linked);
    if(graph.nodes.length)remember(); // Z brings the old one back
    graph=linked;
  }catch{note('The link holds no graph');}
  history.replaceState(null,'',location.pathname+location.search);
}
function open(){openLink();$('cycle').value=graph.cycle??'';selection=new Set();changed();fit();}
addEventListener('hashchange',()=>{if(location.hash.length>1)open();});
open();
