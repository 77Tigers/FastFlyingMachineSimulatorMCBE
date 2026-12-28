// The graph beside the flyer: shows the carry graph of the flyer in view, changes it, and has flyers built for it.
// A graph is {nodes:[{name,x,y}],arrows:[{src,dst,kind,moves}],moves,cycle}: arrows name their segments; moves: what every segment should get per cycle, null is the most that one gets; cycle null is the usual one.
// Dots are nodes too (see isDot): any of the segments with a line to one (an arrow of kind 'line', without moves) may bring the pistons of its arrows.
import {el,R,DOT,curve,strokeWidth,arrowHeads,layout,pureRing,rounded,distance} from './view.js?v=__GRAPH_HASH__';
import {flyersOf,usualCycle,withinMoves,evenMoves,dotNumber,bringers} from './estimate.js?v=__GRAPH_HASH__';
import {read,write,isDot,isLine} from './text.js?v=__GRAPH_HASH__';
import {bodyName,identify} from './blocks.js?v=__GRAPH_HASH__';
import {load} from './constructor.js?v=__GRAPH_HASH__';
import {maker} from './maker.js?v=__GRAPH_HASH__';
import {parseFlyer} from '../flyer-io.js?v=__IO_HASH__';

const $=id=>document.getElementById(id);
const SPACING=125,SETTINGS='fastflyer-graph',BUDGET=80,TRIED=15; // BUDGET: estimates for suggestions, TRIED: so many of the best are built
const SHOWS=['moves','length','possible','limit','live']; // the switches of the menu, #show-NAME; 2: since the defaults changed
const SHOWN_VERSION=2;
/** The blocks that a build may be without, in the order of `BLOCKS` in tools/src/construct/timing.rs: what the page calls them, and the kind of their
 * cells (256: the bit of a sticky piston). */
const BLOCKS=[['slime','Slime',1],['honey','Honey',2],['piston','Piston',9],['sticky','Sticky piston',9|256],['redstone','Redstone block',6],['observer','Observer',7],['rod','Rod',8]];
const shown=name=>$(`show-${name}`).checked;
const nameOf=({src,dst,kind})=>`${src} ${kind} ${dst}`;
const sameArrow=a=>b=>a.src===b.src&&a.dst===b.dst&&a.kind===b.kind;
const copyOf=({nodes,arrows,moves,cycle})=>({nodes:nodes.map(node=>({...node})),arrows:arrows.map(arrow=>({...arrow})),moves,cycle});
/** The arrows with their segments as numbers. */
function numbered({nodes,arrows}){
  const index=new Map(nodes.map((node,i)=>[node.name,i]));
  return arrows.map(arrow=>({...arrow,src:index.get(arrow.src),dst:index.get(arrow.dst)}));
}
/** The segments that may bring the pistons of a node: those with a line to it if it is a dot, else itself. */
function bringersOf({arrows},name){
  const from=arrows.filter(arrow=>isLine(arrow)&&arrow.dst===name).map(({src})=>src).sort();
  return from.length?from:[name];
}
const segmentsOf=graph=>graph.nodes.filter(({name})=>!isDot(name));
/** Dots of a flyer (see estimate.js) as nodes and lines: {names: per dot, nodes, lines}. One that is on the board already keeps its name. */
function dotsFor(dots,names,board){
  const used=new Set(board.nodes.map(({name})=>name)),taken=new Set(),lines=[];
  const own=dots.map(dot=>{
    const from=dot.map(i=>names[i]).sort();
    let name=board.nodes.find(node=>!taken.has(node.name)&&isDot(node.name)&&bringersOf(board,node.name).join()===from.join())?.name;
    for(let i=1;!name;i++)if(!used.has(`dot${i}`))name=`dot${i}`;
    used.add(name);taken.add(name);lines.push(...from.map(src=>({src,dst:name,kind:'line',moves:0})));
    return name;
  });
  return {names:own,nodes:own.map(name=>({name,x:0,y:0})),lines};
}
/** Dots that say nothing go: those without arrows, and those that only one segment has a line to. Two arrows that are the same become one. */
function tidyDots(graph){
  for(const {name} of graph.nodes.filter(({name})=>isDot(name))){
    const from=graph.arrows.filter(arrow=>isLine(arrow)&&arrow.dst===name);
    if(from.length>1&&graph.arrows.some(({src})=>src===name))continue;
    graph.nodes=graph.nodes.filter(node=>node.name!==name);
    const own=graph.arrows.filter(({src})=>src===name);
    graph.arrows=graph.arrows.filter(({src,dst})=>src!==name&&dst!==name);
    for(const arrow of from.length?own:[]){
      arrow.src=from[0].src;
      const twin=graph.arrows.find(sameArrow(arrow));if(twin)twin.moves+=arrow.moves;else graph.arrows.push(arrow);
    }
  }
}
const flyersIn=graph=>flyersOf(graph.nodes.length,numbered(graph),graph.moves).filter(({got})=>got.some(moves=>moves));
/** Does every segment of a flyer get the moves that it should? */
const finished=({got,moves})=>got.every(value=>Math.abs(value-moves)<1e-6);
/** A finished graph says how many moves its segments should get, so that one move too many does not make it another flyer. */
const settled=graph=>({...graph,moves:graph.moves??evenMoves(graph.nodes.length,numbered(graph))});
/** What makes graphs the same: all but where the segments are drawn. */
const shapeOf=graph=>JSON.stringify([segmentsOf(graph).map(node=>node.name).sort(),
  graph.arrows.filter(a=>!isLine(a)).map(a=>`${nameOf({...a,src:bringersOf(graph,a.src).join('|')})} ${Number(a.moves.toFixed(2))}`).sort(),
  ...(moves=>[moves,graph.cycle??usualCycle(moves)])(Math.max(0,...flyersIn(graph).map(flyer=>flyer.moves)))]);
const sameBytes=(a,b)=>a.length===b.length&&a.every((byte,i)=>byte===b[i]);

/** The graph panel of the page. `port` is what the page does for it: engine(): the compiled simulator; install(bytes, how): puts a flyer in view,
 * which must come back as show(bytes, how); origin(bytes): where it would put that one; icon(label): a drawing of a block; remember(): an undo step before a change (moving segments is none); undo(), redo(), canUndo(); seen(bodies): how far
 * right (z) and up (y) the camera sees them; dragging(): whether the mouse holds the flyer; editing(): whether the graph may be changed; point(item), pick(item): {body} or {arrow} as numbered in the flyer, or null; choose(): the graph gets the keys, null if it had them, else {pulls: S is held}; bankPl(bps): the lowest PL in the bank for that speed, or null; edited(): the user changed something; save(): it only looks different;
 * measured(): the flyer in view has been run. */
export function graphPanel(port){
const board=$('board');
const EMPTY={nodes:[],arrows:[],moves:null,cycle:null};
let graph=copyOf(EMPTY);
/** The fields below the graph: what stands in them when they are empty. */
const FIELDS={moves:one=>rounded(one.moves),cycle:one=>usualCycle(one.moves)};
const showFields=()=>{for(const name in FIELDS)$(name).value=graph[name]??'';};
/** The flyer in view: {bytes, names: the segment that each body is, found: what its run showed or null, graph: the one it has or null, shape: of that
 * graph, built: it was made for that graph, follow: the graph on the board becomes that of the flyer once it is known; places and world: where the
 * glue of every body is, in the file and in the page}. */
let flyer=null;
let selection=new Set(),hover=null,marked=null,told=null; // told: what the page points at
let locked=new Set(); // segments that Explore and Auto leave as they are
let now=null,base=null; // the estimates of the graph on the board, and of the graph that the flyer has
const view={x:0,y:0,scale:1,moved:false};
let mouse=null,press=null,over=false; // mouse: where it is on the board, null when away
let focused=false,grip=false; // whether the graph has the keys; grip: whether the mouse is on the handle of the selection
let tick=0; // of the flyer in view as it plays
let drawing={}; // another one for every flyer that is opened: undo leaves the segments of one drawing where they are

const nodeNamed=name=>graph.nodes.find(node=>node.name===name);
/** Whether the flyer in view has the graph on the board. */
const fresh=()=>painting?.fresh??(!!flyer?.graph&&flyer.shape===shapeOf(graph));
let painting=null; // {fresh} during a paint, which asks for it many times

// ---- The flyer in view
let worker=null,job=0,running=null; // running: the flyer that the worker has; another one may be in view by now
function startWorker(){
  worker=new Worker(new URL('./worker.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
  worker.onerror=event=>{
    worker.terminate();worker=running=null;
    say(`Could not read the flyer: ${event.message||'the code did not load. The site may be unreachable, or an ad blocker may be stopping it'}`);
  };
  worker.onmessage=({data})=>{
    if(data.job!==job)return;
    if(running===flyer)measured(data);else running=null; // so that it runs again when an undo brings it back
  };
}
/** Runs the flyer in view if that is still to be done and the graph can be seen. */
function examine(unseen=false){
  if(!flyer||flyer.done||running===flyer||!port.engine()||!board.clientWidth&&unseen!==true)return;
  running=flyer;
  if(!worker)startWorker();
  worker.postMessage({job:++job,module:port.engine(),bytes:flyer.bytes});
  if(!graph.nodes.length)say('Simulating…');
}
/** A flyer by itself. `origin`: where its file starts in the page. */
function flyerOf(bytes,origin=[0,0,0]){
  const {at,bodyOf,bodies}=identify(parseFlyer(bytes)),places=bodies.map(()=>[]);
  for(const [id,i] of at)if(bodyOf[i]>=0)places[bodyOf[i]].push(id);
  const world=places.map(list=>list.map(id=>id.split(',').map((v,k)=>Number(v)+origin[k]).join()));
  return {bytes,bodies,places,world,names:bodies.map(body=>body.name),found:null,graph:null,shape:'',built:false,follow:true};
}
/** Another flyer is in view. `how`: {origin} and nothing more for one that was opened, {again:true} for the same one, {edited:true} after a change of its blocks,
 * {built:{marks,names,graph}} for one that was made for this graph, {explored:{marks,text}} for one whose graph the explorer mode changed too,
 * {saved,undone} for a snapshot. */
function show(bytes,how={}){
  if(how.again||(flyer&&!how.saved&&!how.built&&sameBytes(bytes,flyer.bytes)&&(fresh()||!flyer.graph)))return;
  if(!how.built&&!how.explored){stopBuilding();if(!how.saved)finds=[];}
  const old=flyer;told=null;
  if(how.saved){
    const was=graph;graph=copyOf(how.saved.graph);
    if(how.undone&&how.saved.drawing===drawing)stayPut(was);else drawing=how.saved.drawing??{};
    if(!how.undone){view.moved=false;selection=new Set();}
    flyer=how.saved.flyer;showFields();wanted=shapeOf(graph);
    if(how.saved.locked)locked=new Set(how.saved.locked);
    refresh();examine();
    if(!view.moved)fit();
    if(how.undone&&!fresh())wantFlyer();
    return;
  }
  // Until it is measured it has the numbers of the one before if the graph is the same, and the loads that the builder says.
  const same=how.built&&old?.shape===shapeOf(how.built.graph),last=!same?new Map():old.found?new Map(old.graph.nodes.map(({name})=>[name,realOf(name)])):old.last;
  flyer=flyerOf(bytes,how.origin);
  if(how.built)nameBuilt(how.built,last);
  else if(how.explored)nameExplored(how.explored,old);
  else if(how.edited&&old)flyer.names=keptNames(old,flyer);
  else{graph=copyOf(EMPTY);selection=new Set();locked=new Set();drawing={};view.moved=false;showFields();}
  refresh();examine();
}
/** After an undo the segments that were there are where they were just now, unless most of them are new. */
function stayPut(was){
  const at=new Map(was.nodes.map(node=>[node.name,node])),there=graph.nodes.filter(({name})=>at.has(name));
  if(2*there.length<graph.nodes.length)return;
  let moved=false;
  for(const node of there){const {x,y}=at.get(node.name);moved||=Math.hypot(x-node.x,y-node.y)>1;Object.assign(node,{x,y});}
  if(!moved)return;
  const placed=[...there];for(const node of graph.nodes)if(!there.includes(node))putBeside(node,placed,graph.arrows);
}
/** The body of every segment, by one of its blocks. */
function markedBodies(marks,flyer){
  const corner=[Infinity,Infinity,Infinity],at=new Map();
  for(const id of parseFlyer(flyer.bytes).cells.keys())id.split(',').forEach((v,k)=>{corner[k]=Math.min(corner[k],Number(v));});
  flyer.places.forEach((list,body)=>list.forEach(id=>at.set(id,body)));
  return marks.map(mark=>at.get(corner.map((v,k)=>v+mark[k]).join()));
}
function nameBuilt({marks,names,graph:own},last=new Map()){
  markedBodies(marks,flyer).forEach((body,i)=>{if(body!==undefined)flyer.names[body]=names[i];});
  Object.assign(flyer,{graph:own,shape:shapeOf(own),built:true,follow:false,last:new Map(names.map((name,i)=>[name,{...last.get(name),load:marks[i][3],sure:true}]))});
}
/** The graph of a flyer that was found by exploring, {own, names, anew}: segments that stay where they were keep their names and their places. `text`: the
 * timing; `kept`: the names of the segments that were locked, which come first in it; `anew`: little is left of what was drawn, so it is arranged as a new one (not to be `still`). */
function graphOfFind({marks,text,kept=[]},next,old,still=false){
  const all=(old?keptNames(old,next):next.names).map(name=>kept.includes(name)?null:name),used=new Set([...all,...kept]),names=markedBodies(marks,next).map((body,i)=>{
    let name=kept[i]??all[body];
    for(let i=0;!name;i++)if(!used.has(bodyName(i)))used.add(name=bodyName(i));
    return name;
  });
  const own=graphIn(text,names),there=own.nodes.filter(({name})=>nodeNamed(name));
  const anew=!there.length||!still&&(there.length<2||2*there.length<graph.nodes.length);
  if(anew)arrange(own);
  else{
    for(const node of there){const {x,y}=nodeNamed(node.name);Object.assign(node,{x,y});}
    const placed=[...there];for(const node of own.nodes)if(!there.includes(node))putBeside(node,placed,own.arrows);
  }
  return {own,names,anew};
}
function nameExplored(found,old){
  const {own,names,anew}=graphOfFind(found,flyer,old);
  graph=copyOf(own);showFields();wanted=shapeOf(own);
  if(!view.moved&&(anew||graph.nodes.some(({x,y})=>[[x,board.clientWidth,view.x],[y,board.clientHeight,view.y]].some(([v,size,from])=>Math.abs(from+view.scale*v-size/2)>size/2-2*R))))fit();
  nameBuilt({marks:found.marks,names,graph:own});
}
/** The graph in the text of a timing. */
function graphIn(text,names){
  const words=[...text.matchAll(/^word (\d+)/gm)].map(found=>found[1]);
  const dots=dotsFor([...text.matchAll(/^dot (.+)/gm)].map(([,from])=>from.split(' ')),names,graph),nodes=[...names,...dots.names];
  const arrows=[...text.matchAll(/^arrow (\d+) (\w+) (\d+) (\d+)/gm)].map(([,dst,kind,src,moves])=>({src:nodes[src],dst:nodes[dst],kind,moves:Number(moves)}));
  let cycle=words[0].length;
  // It may be the same a few times over.
  for(let k=cycle>>2;k>1;k--)if(cycle%k===0&&words.every(word=>word===word.slice(0,cycle/k).repeat(k))&&arrows.every(arrow=>arrow.moves%k===0)){
    cycle/=k;for(const arrow of arrows)arrow.moves/=k;
    break;
  }
  const moves=words[0].slice(0,cycle).replaceAll('0','').length;
  return {nodes:nodes.map(name=>({name,x:0,y:0})),arrows:[...dots.lines,...arrows],moves,cycle:cycle===usualCycle(moves)?null:cycle};
}
/** After a change of the blocks a body keeps the name of the one that most of its blocks were in. */
function keptNames(old,flyer){
  const was=new Map(),votes=[],names=Array(flyer.names.length).fill(null),used=new Set();
  old.world.forEach((list,body)=>list.forEach(id=>was.set(id,body)));
  flyer.world.forEach((list,body)=>{
    const count=new Map();for(const id of list)if(was.has(id))count.set(was.get(id),(count.get(was.get(id))||0)+1);
    for(const [from,n] of count)votes.push([n,body,old.names[from]]);
  });
  for(const [,body,name] of votes.sort((a,b)=>b[0]-a[0]||a[1]-b[1]))if(!names[body]&&!used.has(name)){names[body]=name;used.add(name);}
  return names.map(name=>{for(let i=0;!name;i++)if(!used.has(bodyName(i)))name=bodyName(i);used.add(name);return name;});
}
function measured({error,graph:found,progress,done}){
  if(error)return say(`Could not read the flyer: ${error}`);
  if(!found){if(!graph.nodes.length)say(`Simulating… ${Math.min(99,Math.round(progress*100))}%`);return;}
  const follow=flyer.found?!flyer.built&&fresh():flyer.follow;
  flyer.found=found;flyer.done=done;
  if(!flyer.built){flyer.graph=graphOf(found,flyer.names);flyer.shape=shapeOf(flyer.graph);}
  if(follow){
    const nodes=flyer.graph.nodes,old=new Map(graph.nodes.map(node=>[node.name,node])),added=nodes.filter(node=>!old.has(node.name));
    for(const node of nodes)if(old.has(node.name))Object.assign(node,{x:old.get(node.name).x,y:old.get(node.name).y});
    if(added.length===nodes.length)arrange(flyer.graph,bodiesOfGraph(flyer.graph));
    else added.forEach(node=>putBeside(node,nodes.filter(other=>!added.includes(other)),flyer.graph.arrows));
    graph=copyOf(flyer.graph);showFields();wanted=flyer.shape;
    if(!view.moved)fit();
    if(!nodes.length)say('No slime or honey');
  }
  refresh();port.measured();
}
/** The graph that a run showed. Without a cycle the moves are per second. */
function graphOf({nodes,dots,edges,cycle},names){
  const own=dotsFor(dots,names,graph),nameAt=node=>node<0?own.names[dotNumber(node)]:names[node];
  const most=Math.max(0,...nodes.map(node=>node.moves)),whole=value=>Math.abs(value-Math.round(value))<.02?Math.round(value):value;
  const all={nodes:[...nodes.map((_,i)=>({name:names[i],x:0,y:0})),...own.nodes],
    arrows:[...own.lines,...edges.filter(edge=>edge.moves>=.05).map(({src,dst,kind,moves})=>({src:nameAt(src),dst:names[dst],kind,moves:whole(moves)}))],
    moves:null,cycle:(cycle||10)===usualCycle(most)?null:cycle||10};
  tidyDots(all);return cycle?settled(all):all;
}
/** A place for a new segment: near those that it has arrows with, where there is most room. */
function putBeside(node,others,arrows){
  const near=others.filter(({name})=>arrows.some(a=>(a.src===node.name&&a.dst===name)||(a.dst===node.name&&a.src===name))),from=near.length?near:others;
  const [x,y]=['x','y'].map(axis=>from.reduce((sum,other)=>sum+other[axis],0)/from.length);
  let best=null;
  for(const r of [.9,1.3])for(let k=0;k<24;k++){
    const at=[x+r*SPACING*Math.cos(k*Math.PI/12),y+r*SPACING*Math.sin(k*Math.PI/12)],room=Math.min(SPACING,...others.map(other=>distance(at,[other.x,other.y])));
    if(!best||room>best.room+1)best={room,at};
  }
  [node.x,node.y]=best.at;others.push(node);
}
/** A segment or arrow of the graph as numbered in the flyer, and back. */
function inFlyer(item){
  if(!item||!flyer)return null;
  const body=name=>flyer.names.indexOf(name);
  if(!item.arrow)return body(item.node)<0?null:{body:body(item.node)};
  const {src,dst,kind}=item.arrow,from=bringersOf(graph,src).map(body),arrow={src:from[0],dst:body(dst),kind,from,pistons:[],ticks:[]};
  if(isLine(item.arrow)||arrow.dst<0||from.includes(-1))return null;
  // The builder may do with only some of those that a dot allows.
  const {dots,edges=[]}=flyer.found??{},all=edges.map(edge=>({...edge,from:bringers(dots,edge.src)})).filter(edge=>edge.dst===arrow.dst&&edge.kind===kind&&edge.from.every(i=>from.includes(i)));
  const same=all.filter(edge=>edge.from.length===from.length),both=key=>[...new Set((same.length?same:all).flatMap(edge=>edge[key]))].sort((a,b)=>a-b);
  return {arrow:{...arrow,pistons:both('pistons'),ticks:both('ticks')}};
}
function inGraph(item){
  if(!item||!flyer)return null;
  if(!item.arrow)return {node:flyer.names[item.body]};
  const {src,from=bringers(flyer.found?.dots,src),dst,kind}=item.arrow,names=from.map(i=>flyer.names[i]).sort();
  const all=graph.arrows.filter(arrow=>arrow.dst===flyer.names[dst]&&arrow.kind===kind).map(arrow=>[arrow,bringersOf(graph,arrow.src)]);
  const [arrow]=all.find(([,by])=>by.join()===names.join())??all.find(([,by])=>names.every(name=>by.includes(name)))??[];
  return {arrow:arrow??{src:names[0],dst:flyer.names[dst],kind}};
}

// ---- Changing the graph. Every function here calls changed() once, and port.remember() before it.
function changed(){
  tidyDots(graph);
  const names=new Set(graph.nodes.map(node=>node.name));
  [selection,locked]=[selection,locked].map(set=>new Set([...set].filter(name=>names.has(name))));
  refresh();
  if(shapeOf(graph)!==wanted)wantFlyer();
  port.edited();
}
/** Segments were moved: no undo step, and nothing to build. */
function placed(){refresh();port.edited();}
/** After anything that may change what is shown. */
function refresh(){
  aim();update();showFacts();draw();wantAdvice();
}
function freeName(){
  const used=new Set(graph.nodes.map(node=>node.name));
  for(let i=0;;i++)if(!used.has(bodyName(i)))return bodyName(i);
}
function addNode([x,y]){
  const node={name:freeName(),x,y};
  graph.nodes.push(node);return node.name;
}
/** Whether there can be an arrow, or a line to a dot: that may not be one of those that it moves. */
const canJoin=(src,dst)=>src!==dst&&!(isDot(dst)?isDot(src)||graph.arrows.some(arrow=>arrow.src===dst&&arrow.dst===src):bringersOf(graph,src).includes(dst));
/** One more push or pull of `dst` by each source. If it is a dot they get a line to it. */
function connect(sources,dst,kind){
  for(const src of sources)if(canJoin(src,dst)){
    const line=isDot(dst),arrow={src,dst,kind:line?'line':kind,moves:line?0:1},old=graph.arrows.find(sameArrow(arrow));
    if(!old)graph.arrows.push(arrow);else if(!line)old.moves++;
  }
}
/** The arrow or its dot, if `src` can bring its pistons as well. */
const canShare=(src,arrow)=>!!arrow&&!isDot(src)&&(isLine(arrow)?canJoin(src,arrow.dst):isDot(arrow.src)?canJoin(src,arrow.src):src!==arrow.src&&src!==arrow.dst);
/** `src` may bring the pistons of this arrow too: a dot comes on it, unless it has one. */
function share(src,arrow){
  let dot=isLine(arrow)?arrow.dst:arrow.src;
  if(!isDot(dot)){
    const [x,y]=lines().find(one=>one.arrow===arrow).line.at(.5);
    [dot]=dotsFor([[]],[],graph).names;graph.nodes.push({name:dot,x,y});
    graph.arrows.push({src:arrow.src,dst:dot,kind:'line',moves:0});arrow.src=dot;
  }
  connect([src],dot);
}
/** Arrows from everything selected to `name` (Ctrl+click), or to a new segment (Shift+click). */
function extend(name,kind){
  const from=[...selection];
  if(name&&!from.some(src=>src!==name)){selection=new Set([name]);draw();return;}
  port.remember();
  name??=addNode(toGraph(mouse));
  connect(from,name,kind);
  if(from.length<2)selection=new Set([name]); // so that further clicks make a chain
  changed();
}
function remove(names,arrow){
  if(!names.size&&!arrow)return;
  port.remember();
  graph.nodes=graph.nodes.filter(node=>!names.has(node.name));
  graph.arrows=graph.arrows.filter(other=>other!==arrow&&!names.has(other.src)&&!names.has(other.dst));
  if(!graph.nodes.length){graph=copyOf(EMPTY);showFields();} // what comes next is another flyer
  changed();
}
/** Gives an arrow all the moves that its segment still misses. */
function fillMoves(arrow){
  const {flyer:one}=now.byArrow.get(nameOf(arrow))??{},at=one?.nodes.findIndex(i=>graph.nodes[i].name===arrow.dst);
  const missing=one?.got?one.moves-one.got[at]:0;
  if(missing>.05)setMoves(arrow,arrow.moves+missing);
}
function setMoves(arrow,moves){
  if(isLine(arrow)&&moves>0)return;
  if(moves<=0)return remove(new Set(),arrow);
  port.remember();arrow.moves=moves;changed();
}
function flip(arrow){
  if(isLine(arrow))return;
  port.remember();
  arrow.kind=arrow.kind==='push'?'pull':'push';
  const twin=graph.arrows.find(other=>other!==arrow&&sameArrow(arrow)(other));
  if(twin){arrow.moves+=twin.moves;graph.arrows=graph.arrows.filter(other=>other!==twin);}
  changed();
}

// ---- Copy and paste
const part=names=>({nodes:graph.nodes.filter(node=>names.has(node.name)),
  arrows:graph.arrows.filter(({src,dst})=>names.has(src)&&names.has(dst)),moves:graph.moves,cycle:graph.cycle});
function paste(text,at){
  let added;
  try{added=read(text);}catch(error){note(error.message);return;}
  if(!added.nodes.length)return;
  if(!added.placed)arrange(added);
  port.remember();
  const first=!graph.nodes.length,[left,top,right,bottom]=bounds(added.nodes);
  const dx=at[0]-(left+right)/2,dy=at[1]-(top+bottom)/2,names=new Map();
  for(const node of added.nodes){
    const name=!nodeNamed(node.name)?node.name:isDot(node.name)?dotsFor([[]],[],graph).names[0]:freeName();names.set(node.name,name);
    graph.nodes.push({name,x:node.x+dx,y:node.y+dy});
  }
  for(const arrow of added.arrows)graph.arrows.push({...arrow,src:names.get(arrow.src),dst:names.get(arrow.dst)});
  if(first){({moves:graph.moves,cycle:graph.cycle}=settled(added));showFields();}
  selection=new Set(names.values());changed();
  if(first)fit();
}
/** Keys and the clipboard are for the half that was clicked last. */
const active=()=>focused&&!document.activeElement?.matches('input:not([type=checkbox]), textarea, select');
function copySelected(event){
  if(!active()||!graph.nodes.length)return false;
  event.preventDefault();
  event.clipboardData.setData('text/plain',write(selection.size?part(selection):graph));
  if(!selection.size)note('Copied the whole graph');
  return selection.size>0;
}
document.addEventListener('copy',copySelected);
document.addEventListener('cut',event=>{if(port.editing()&&copySelected(event))remove(new Set(selection));});
document.addEventListener('paste',event=>{
  if(!active()||!port.editing())return;
  event.preventDefault();
  paste(event.clipboardData.getData('text/plain'),toGraph(mouse||[board.clientWidth/2,board.clientHeight/2]));
});

// ---- Estimates, in a worker
const known=new Map(); // by flyer, the most recently used last
const avoid=new Map(); // per flyer the timings that could not be built
let estimator=null,working=null,waiting=0;
function startEstimator(){
  const mine=estimator=new Worker(new URL('./estimator.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
  const failed=({message})=>{if(mine===estimator)noEstimate(message);};
  estimator.onerror=failed;
  load().then(module=>mine.postMessage({module}),failed);
  estimator.onmessage=({data:{key,result}})=>{
    if(!result){working=key;return;}
    working=null;known.set(key,result);
    while(known.size>200)known.delete(known.keys().next().value);
    update();showFacts();draw();wantAdvice();
    if(wish)start();
  };
}
/** The estimator did not load, or broke. The next change of the graph starts another one. */
function noEstimate(why='the constructor did not load'){
  estimator.terminate();estimator=working=null;
  if(wish){wish=false;later=null;showSeeking();}
  if(!make.busy&&!scout.busy)tell(`No timing: ${why}`,true);
}
/** Estimate these flyers, dropping any other that the worker is busy with. */
function ask(jobs){
  if(working&&!jobs.some(job=>job.key===working)){estimator.terminate();estimator=null;working=null;}
  if(!jobs.length)return;
  if(!estimator)startEstimator();
  estimator.postMessage(jobs.filter(job=>job.key!==working));
}
/** New estimates when every flyer is known; else the old ones stay a moment, then wait greyed. */
function update(){
  const all=()=>{const next=measure(graph,now);return [next,flyer?.graph&&!fresh()?measure(flyer.graph,base):next];},[next,under]=all();
  const jobs=[...new Map([...next.flyers,...under.flyers].filter(one=>one.pending).map(({job})=>[job.key,job])).values()];
  clearTimeout(waiting);
  if(exploring()&&fresh()){[now,base]=[next,under];return;} // the next graph comes soon
  if(!jobs.length||!now)[now,base]=[next,under];
  ask(jobs);
  if(jobs.length)waiting=setTimeout(()=>{[now,base]=all();showFacts();draw();},150);
}
/** {flyers: left to right, with the `names` of their segments, as the graph may have changed since; byName, byArrow: the flyer of every segment and arrow, and its
 * place in that flyer, or the last known one while it waits}. */
function measure(graph,last){
  const byName=new Map(),byArrow=new Map();
  const flyers=flyersIn(graph).map(one=>{
    const cycle=graph.cycle??usualCycle(one.moves),prefer=wordsIn(graph,one,cycle),arrows=withinMoves(one);
    const key=JSON.stringify([one.nodes.length,one.dots,arrows,one.moves,cycle,prefer.map(word=>word?.join('')??'')]),got=known.get(key);
    if(got){known.delete(key);known.set(key,got);}
    const job={key,count:one.nodes.length,dots:one.dots,arrows,moves:one.moves,cycle,avoid:avoid.get(key)??[],prefer};
    const result={...one,names:one.nodes.map(i=>graph.nodes[i].name),cycle,job,...got??{pending:true}};
    result.x=Math.min(...one.nodes.map(i=>graph.nodes[i].x));
    const name=i=>graph.nodes[i].name,before=(map,key)=>({...last?.[map].get(key),waiting:true});
    one.nodes.forEach((i,at)=>byName.set(name(i),got?{flyer:result,at}:before('byName',name(i))));
    one.from.forEach((i,at)=>{const key=nameOf(graph.arrows[i]);byArrow.set(key,got?{flyer:result,at}:before('byArrow',key));});
    return result;
  }).sort((a,b)=>a.x-b.x);
  return {flyers,byName,byArrow};
}

/** The words that the segments of a flyer in the graph have in the flyer in view, so that a timing keeps them if it can: then a build from
 * that flyer can keep their blocks. */
function wordsIn(graph,one,cycle){
  const found=flyer?.found;
  if(!found?.exact||found.cycle!==cycle)return [];
  return one.nodes.map(i=>found.nodes[flyer.names.indexOf(graph.nodes[i].name)]?.word??null);
}

// ---- The numbers to show: measured, or what was measured plus the change of the estimate, marked by a question mark
/** A segment as estimated: {load, length, word, missing: moves, waiting}, without load if there is no estimate; or null. */
function guessOf(from,name){
  const {flyer:one,at,waiting}=from?.byName.get(name)??{};if(!one)return null;
  const {loads,extra,timing,got,moves}=one,missing=Math.abs(moves-got[at])>.05?`${rounded(got[at])} of ${rounded(moves)} moves`:'';
  if(!loads)return {waiting,missing};
  return {waiting,missing,load:loads[at],length:extra[at]+1,word:timing.words?.[at]};
}
/** The same for a segment of the flyer in view. */
function realOf(name){
  const node=flyer?.found?.nodes[flyer.names.indexOf(name)];
  return node&&{load:node.load,length:node.length,word:node.word,sure:true};
}
/** What to show for a segment. `sure`: measured; `possible`: the load that the graph alone should need. After a change: what was measured
 * plus the change of the estimate, but at most 1 more than the estimate, as a build may as well start afresh
 * (flyers/WIP/experiments/one_page_20261217/NOTES.md has how well that guesses). */
function factsOf(name){
  const guess=guessOf(now,name),real=realOf(name),possible=guess?.load;
  if(fresh())return {...real??flyer.last?.get(name)??{...guess,waiting:true},possible};
  if(guess?.load===undefined)return guess;
  const was=real&&guessOf(base,name),R=Math.round;
  return {...guess,possible,load:was?.load===undefined?guess.load:Math.max(1,Math.min(R(guess.load)+1,real.load+R(guess.load)-R(was.load)))};
}

/** What to show for an arrow: {ticks: when in the cycle it starts a move of its segment}, or null. */
function arrowFacts(arrow){
  if(fresh()&&flyer.found){const edge=inFlyer({arrow})?.arrow;return edge?.ticks&&{ticks:edge.ticks};}
  const {flyer:one,at}=now.byArrow.get(nameOf(arrow))??{};
  if(!one?.timing?.words)return null;
  return {ticks:[...new Set(one.timing.fires.filter(([arrow])=>arrow===at).map(([,tick])=>tick))].sort((a,b)=>a-b)};
}
/** The arrows that make the heaviest segments long, by the estimate. */
function stretching(heavy){
  const found=new Set();
  for(const name of heavy){
    const {flyer:one,at}=now.byName.get(name)??{};
    for(const i of one?.stretch?.[at]??[])found.add(graph.arrows[one.from[i]]);
  }
  return found;
}
/** Why an arrow keeps the segments from making all their moves in a row, which would be lighter; '' if it does not, if the flyer in view shows how it goes,
 * or if the graph has no timing yet: then other things are wrong first. */
function oddness(arrow){
  const {flyer:one,at}=now.byArrow.get(nameOf(arrow))??{};
  if(fresh()||!port.editing()||!one?.timing?.words||!finished(one))return '';
  const odd=one.rows.odd.find(([i])=>i===at);
  if(!odd)return '';
  return odd[1]===0?`${arrow.src} and ${arrow.dst} move together`:odd[1]?`${arrow.src} moves ${odd[1]} rt after ${arrow.dst}`:'Does not fit the timing';
}
/** Can the segment of a dragged arrow push or pull this one, with all moves of all segments in a row? */
function fits(from,to,kind){
  const a=now.byName.get(from),b=now.byName.get(to);
  return !a?.flyer?.rows||a.flyer!==b?.flyer||a.flyer.rows[kind][a.at].includes(b.at);
}
/** How many blocks longer arrows make segments, by the estimate, for what the mouse points at: {arrows: by name, for a segment; nodes: by name, for an arrow}. */
function lengthening(item){
  const arrows=new Map(),nodes=new Map();
  for(const {name} of item?graph.nodes:[]){
    const {flyer:one,at}=now.byName.get(name)??{};
    if(!item.arrow&&name!==item.node)continue;
    for(const [i,most] of one?.longer?.[at]??[]){
      // The flyer in view can have it shorter than the estimate: then the arrow costs less.
      const arrow=graph.arrows[one.from[i]],blocks=Math.min(most,(factsOf(name).length??0)-(one.extra[at]+1-most));
      if(blocks<=0)continue;
      if(!item.arrow)arrows.set(nameOf(arrow),blocks);else if(sameArrow(item.arrow)(arrow))nodes.set(name,blocks);
    }
  }
  return {arrows,nodes};
}
/** The tick of the cycle that the flyer in view has just played, or null if that cannot be shown. */
function played(){
  const cycle=fresh()&&shown('live')&&flyer.found?.exact&&flyer.found.cycle;
  return cycle&&tick>0?(tick-1)%cycle:null;
}

function showFacts(){
  const warnings=new Set(),list=values=>values.join(' · ')||'—',real=fresh()&&flyer.found;let few=0,many=0;
  const limits=now.flyers.map(({names,moves,cycle,got,loads,expected,timing,open,pending})=>{
    const most=Math.max(...names.map(name=>factsOf(name)?.load??0));
    if(real)return Math.max(most,now.flyers.length>1?0:real.heaviest); // the start may take a heavier move than the cycle
    if(fresh()&&flyer.last)return most;
    few+=got.filter(value=>moves-value>.05).length;many+=got.filter(value=>value-moves>.05).length;
    if(pending)return '…';
    const possible=cycle>2*moves&&loads,untimed=possible&&(timing.reason==='timing'||timing.reason==='power'),never=untimed&&timing.complete;
    if(!possible)warnings.add('cycle too short');else if(never)warnings.add('no timing works');
    else if(untimed)warnings.add('no timing found yet');
    if(open.size)warnings.add('dashed loops do not close');
    if(!possible||never)return '—';
    // From what a very good build may reach to what a usual one gets.
    const low=Math.round(most),usual=Math.round(expected);
    return usual>low?`${low}–${usual}?`:`${low}?`;
  });
  for(const [count,what] of [[few,'short of moves'],[many,'with too many moves']])if(count)warnings.add(`${count} segment${count>1?'s':''} ${what}`);
  if(real&&real.nodes.length&&!real.edges.length)warnings.add('nothing moves');
  else if(real&&!real.cycle&&real.nodes.length)warnings.add('never repeats itself: moves per second');
  const needs=list(limits);
  $('pl').textContent=needs===$('push-limit').value||!now.flyers.length||real&&!real.edges.length?'':needs.endsWith('?')?needs:`needs ${needs}`;
  $('speed').textContent=now.flyers.length?`${list(now.flyers.map(({moves,cycle})=>Number((10*moves/cycle).toFixed(2))))} bps`:'';
  // The lowest PL in the bank for a flyer that is as fast.
  const [one,...more]=now.flyers,best=one&&!more.length?port.bankPl(10*one.moves/one.cycle):null;
  $('bank-pl').textContent=best===null?'':`bank ${best}`;$('bank-pl').classList.toggle('beaten',best!==null&&plNow()<best);
  for(const name in FIELDS)$(name).placeholder=now.flyers.map(FIELDS[name]).join(' · ')||'auto';
  wrongs=[...warnings];showState();
  const editing=port.editing();
  for(const name in FIELDS)$(name).disabled=!editing;
  $('undo').disabled=!editing||!port.canUndo();$('tidy').disabled=graph.nodes.length<2;
  if(graph.nodes.length||!flyer)say('');
  if(advice.list.length)showAdvice();
}
/** Whether an arrow has another number of moves from cycle to cycle, as chance says which piston fires first: its number is the average. */
const varies=({moves})=>fresh()&&!!flyer.found?.cycle&&!flyer.found.exact&&Math.abs(moves-Math.round(moves))>=.05;
/** A message in place of the graph. */
function say(text){$('graph-note').textContent=text||(!graph.nodes.length&&port.editing()?'Double-click to add a segment':'');}
// The line below the graph: a message for a moment, else what the build is at (in Edit mode only: in View mode nothing is built) and what is wrong.
let message='',messageTimer=0,wrongs=[],state={text:'',bad:false};
function showState(){
  const building=port.editing()?state.text:'',parts=[...building?[building]:[],...wrongs];
  // What is wrong stays there while the mouse moves over arrows.
  const bad=!!wrongs.length||!!building&&state.bad,arrow=!bad&&hover?.arrow,hint=arrow?varies(arrow)?`${rounded(arrow.moves)} on average, by chance`:oddness(arrow):'';
  $('graph-state').textContent=message||hint||parts.join(' · ')||(flyer?.graph&&!fresh()?'The flyer has another graph':'');
  $('graph-state').title=$('graph-state').textContent;
  $('graph-state').classList.toggle('warning',!!message||bad);
  $('graph-state').classList.toggle('idle',!message&&!parts.length);
}
function note(text){
  message=text;showState();
  clearTimeout(messageTimer);messageTimer=setTimeout(()=>{message='';showState();},3500);
}

// ---- The blocks that a build may use. What is there already may stay.
const without=new Set();
const blockButtons=BLOCKS.map(([name,label])=>{
  const button=document.createElement('button');
  button.type='button';button.append(port.icon(label));
  button.onclick=()=>{
    if(!without.delete(name))without.add(name);
    button.blur();showBlocks();saveSettings();
    finds=[];again();
  };
  return button;
});
function showBlocks(){
  blockButtons.forEach((button,i)=>{
    const [name,label]=BLOCKS[i],on=!without.has(name);
    button.setAttribute('aria-pressed',String(on));button.setAttribute('aria-label',label);
    button.title=`${label}: ${on?'a new flyer may use it. Click to do without':'not for new flyers. Click to allow it'}`;
  });
}
/** What a flyer may be made of has changed. */
function again(){
  if(scout.busy){const {auto}=seeking;stopBuilding();seek(auto);}
  else if(make.busy){stopBuilding();start(true);}
  showAdvice();
}
const withoutBits=()=>BLOCKS.reduce((bits,[name],i)=>bits|without.has(name)<<i,0);
/** Does the flyer in view have any of them? */
const hasThem=()=>[...parseFlyer(flyer.bytes).cells.values()].some(cell=>BLOCKS.some(([name,,kind])=>without.has(name)&&kind===((cell&15)===9?cell&(15|256):cell&15)));
/** The line of a timing for that. */
const withoutText=()=>without.size?`without ${BLOCKS.map(([name])=>name).filter(name=>without.has(name)).join(' ')}\n`:'';

// ---- Building. Only a change of the graph starts it.
let soon=0,wish=false; // wish: start when the timing is known
let wanted=''; // the shape of the graph that a flyer was last made or asked for
let making=null; // what the maker is at
const tell=(text,bad=false)=>{state={text,bad};showState();};
const tellWork=()=>tell(`PL ${making.pl} · improving${making.share===null?'…':` ${Math.round(100*making.share)}%`}`);
const make=maker({
  found({bytes,marks,weight}){
    making.pl=Math.floor(weight);
    port.install(bytes,{built:{marks,names:making.names,graph:making.graph}});
    flyer.pl=making.pl;tellWork();
    if(later||!port.editing())settle(); // a flyer that is being watched stays as it is
  },
  went(share){making.share=share;if(making.pl!==undefined)tellWork();},
  ended(failed){
    if(!failed)return settle();
    const {job,words}=making;
    if(failed.timing&&job.avoid.length<5){ // try the next best timing
      avoid.set(job.key,[...job.avoid,words]);known.delete(job.key);wish=true;return update();
    }
    later=null;showSeeking();
    tell(`Cannot build this: ${failed.error}`,true);
  },
});
function settle(){
  make.finish();tell(`Built at PL ${making.pl}`);
  if(!later)return check();
  const {auto}=later;later=null;seek(auto);
}
function stopBuilding(){clearTimeout(soon);wish=false;later=null;make.stop();scout.stop();seeking=null;tell('');showSeeking();}
/** The graph was changed: make a flyer for it, if that is switched on. */
function wantFlyer(){
  stopBuilding();stopChecking();finds=[];wanted=shapeOf(graph);
  if($('build').checked&&!fresh()&&graph.arrows.length)soon=setTimeout(start,400);
}
/** Why no flyer can be made for the graph on the board, or nothing. */
function problem(){
  const [one,...more]=now.flyers;
  return !one?'Draw some arrows first':more.length?'These are separate flyers: connect them, or delete all but one'
    :one.nodes.length<segmentsOf(graph).length?'Some segments have no arrows':!finished(one)?'Every segment needs the same number of moves'
    :one.arrows.some(arrow=>arrow.moves%1)?'Arrows need whole numbers of moves':one.timing&&!one.timing.words?one.timing.complete?'No timing works for this graph':'Found no timing for this graph':'';
}
/** `on`: the flyer in view is one of this graph, look for a lighter one. */
function start(on=false){
  wish=false;
  const [one]=now.flyers;
  if(fresh()&&!on)return tell('');
  if(one&&(one.pending||one.nodes.some(i=>now.byName.get(graph.nodes[i].name)?.waiting!==undefined))){wish=true;tell('Looking for a timing…');if(!estimator)update();return;}
  const why=problem();if(why){later=null;showSeeking();return tell(why,true);}
  making={job:one.job,words:one.timing.words,names:one.nodes.map(i=>graph.nodes[i].name),graph:copyOf(graph),share:null};
  // Only what is lighter than the flyer in view may take its place.
  const pl=!on||!fresh()||hasThem()?null:flyer.pl??plNow();
  if(pl!==null)making.pl=pl;
  if(pl===null)tell('Building…');else tellWork();
  make.start(withoutText()+one.timing.text,flyer?.bytes,pl??Infinity);
}

// ---- Explore: first the lightest flyer of this graph, then small changes of the graph (explore.rs). What it finds goes into the list of suggestions;
// with `auto` it is put in view at once, as one undo step in all, and it goes on until it is told to stop.
let seeking=null,later=null; // seeking: what it is at; later: {auto} when there is no flyer of this graph yet to start from
let inVain=null; // the finds after an Explore that added none to them, for as long as they are the same ones
let finds=[]; // {find:true, pl, bytes, marks, text: the timing if the graph is another one, names and graph if not, free: without blocks that the flyer in view has, kept: see graphOfFind}
const effort=()=>2**Number($('effort').value);
const showEffort=()=>{const label=`${effort()}×`;$('effort-label').textContent=label;$('effort').setAttribute('aria-valuetext',label);};
const scout=maker({effort,
  found({bytes,marks,weight,explored,text}){
    const pl=Math.floor(weight),{names,graph,free,kept}=seeking,one={find:true,pl,bytes,marks,text:explored?text:null,names,graph,free,kept};
    finds=[one,...finds.filter(old=>old.pl!==pl)];seeking.found=true;
    if(seeking.auto)takeFind(one);
    showAdvice();
  },
  went(share,explores){Object.assign(seeking,{share,explores});showSeeking();},
  ended:doneSeeking,
});
const exploring=()=>!!seeking?.auto&&scout.busy;
function seek(auto){
  if(scout.busy){
    if(seeking.auto===auto)return stopSeeking();
    seeking.auto=auto;scout.keepGoing(auto);
    const best=ranked()[0];
    if(auto&&best?.find)takeFind(best);
    showAdvice();return refresh();
  }
  if(later){later=null;stopBuilding();return;}
  if(!graph.arrows.length)return note('Draw some arrows first');
  if(!fresh()){later={auto};showSeeking();if(!make.busy)start();return;} // first a flyer of this graph
  if(make.busy)make.finish();
  const best=auto&&ranked()[0];
  if(best&&isBuilt(best))take(best);
  const pl=flyer.pl??plNow(),free=hasThem(),[one]=now.flyers;
  if(pl===null)return note('The flyer is still being measured');
  stopChecking();tell('');
  const kept=[...locked],may=['same','keep','any'].indexOf($('may').value);
  // A build of this graph would make the locked ones anew.
  const text=kept.length||!one||one.pending||problem()?'':withoutText()+one.timing.text;
  seeking={auto,free,share:null,explores:!text,names:text&&one.nodes.map(i=>graph.nodes[i].name),graph:copyOf(graph),kept};
  scout.keepGoing(auto);
  // Any flyer without the blocks that are left out is better than one that has them: the builder says 999 for those.
  scout.start(text,flyer.bytes,free?999:pl,!text?'now':may?'on':'',withoutBits(),{may,locked:kept.map(blockOf)});
  showAdvice();
}
/** Where a block of a segment is, from the corner of all glue. */
function blockOf(name){
  const at=id=>id.split(',').map(Number),all=flyer.places.flat().map(at),corner=[0,1,2].map(k=>all.reduce((least,p)=>Math.min(least,p[k]),Infinity));
  return at(flyer.places[flyer.names.indexOf(name)][0]).map((v,k)=>v-corner[k]);
}
function stopSeeking(){scout.finish();seeking.stopped=true;doneSeeking();}
function doneSeeking(failed){
  const {auto,went,found,stopped}=seeking;seeking=null;
  if(!failed&&!found&&!stopped)inVain=finds;
  tell(failed?`Cannot explore from this flyer: ${failed.error}`:went?`Now at PL ${flyer.pl}`:auto?'Found nothing lighter':'',!!failed);
  refresh();showAdvice();
  if(auto&&went&&!held()&&$('auto-tidy').checked)tidy(); // it stayed as it was drawn meanwhile
}
/** Puts a find in view: one undo step, or one for all that `auto` takes. */
function takeFind(one){
  if(!seeking?.auto||!seeking.went)port.remember();
  if(seeking?.auto)seeking.went=true;
  if(one.text)port.install(one.bytes,{explored:one});
  else{graph=copyOf(one.graph);showFields();wanted=shapeOf(graph);port.install(one.bytes,{built:one});}
  flyer.pl=one.pl; // the finds stay, for after an undo: the list shows only lighter ones
}
function showSeeking(){
  for(const [id,auto,name] of [['explore',false,'Explore'],['auto',true,'Auto']]){
    const on=(scout.busy&&seeking||later)?.auto===auto;
    $(id).textContent=on?'Stop':name;$(id).setAttribute('aria-pressed',String(on));$(id).disabled=!port.editing();
  }
  const {share,explores}=seeking??{};
  $('suggest-state').textContent=seeking?`${explores&&$('may').value!=='same'?'other graphs':'this graph'}${share===null?'…':` ${Math.round(100*share)}%`}`:inVain===finds?'nothing lighter found':advice.why||(!advice.done?'looking…':listed.length?'':'press Explore');
}

// ---- Suggestions: small changes that lower the PL (suggest.js), searched in a worker. Only the built PL counts,
// so in Edit mode, while nothing else is built, the best ones are built from the flyer in view, a short build each (`check` of a suggestion: 'busy', or
// {pl, bytes, marks} of the lightest flyer, or {failed}). Those that build lighter come first; taking one puts its flyer in view at once.
let advice={key:'',list:[],done:true},adviser=null,preview=null,checking=null;
const checker=maker({seeds:4,most:1.25,effort,
  found(got){if(checking)checking.best=got;},
  ended(){
    const {one,best}=checking;checking=null;
    one.check=best?{pl:Math.floor(best.weight),bytes:best.bytes,marks:best.marks}:{failed:true};
    showAdvice();check();
  },
});
/** Builds the next suggestion that is not built yet, if the flyer in view is that of the graph and nothing else is being built. */
function check(){
  if(checking||make.busy||scout.busy||!fresh()||!flyer?.found||!port.editing())return;
  const one=ranked().slice(0,TRIED).find(one=>!one.find&&!one.check);if(!one)return;
  checking={one,best:null};one.check='busy';showAdvice();
  checker.start(withoutText()+one.text,flyer.bytes);
}
function stopChecking(){
  if(!checking)return;
  checker.stop();delete checking.one.check;checking=null;
}
/** The suggestions in the order to show them: the built ones first, as their PL is certain, then by what the numbers say; not those that built no lighter. */
function ranked(){
  const shown=plNow(),pl=one=>one.find?one.pl:one.check?.pl??plAfter(one),changes=one=>one.did?.length??0;
  return [...finds,...advice.list].filter(one=>!one.check?.failed&&(shown===null||pl(one)<shown||one.free&&hasThem()))
    .sort((a,b)=>isBuilt(b)-isBuilt(a)||pl(a)-pl(b)||a.pl-b.pl||(a.burden??0)-(b.burden??0)||changes(a)-changes(b));
}
const isBuilt=one=>!!(one.find||one.check?.pl);
/** The PL shown for the graph on the board, if it is one flyer. */
function plNow(){
  const [one,...more]=now.flyers;if(!one||more.length)return null;
  const loads=one.names.map(name=>factsOf(name)?.load);
  return loads.every(load=>load!==undefined)?Math.max(...loads.map(Math.round)):null;
}
/** What the PL should be after a suggestion: the most of the numbers that its segments will show (as in factsOf). */
function plAfter(one){
  return Math.max(...one.loads.map((load,i)=>{
    const name=one.names[i],real=name&&realOf(name),was=real&&guessOf(base,name)?.load;
    return was===undefined||!real?Math.round(load):Math.max(1,Math.min(Math.round(load)+1,real.load+Math.round(load)-Math.round(was)));
  }));
}
function wantAdvice(){
  const [one,...more]=now.flyers,fixed=$('may').value==='same'||locked.size>0,open=port.editing()&&!exploring()&&!fixed;
  const whole=open&&one&&!more.length&&one.nodes.length===segmentsOf(graph).length&&finished(one)
    &&one.arrows.every(arrow=>arrow.moves%1===0)&&Number.isInteger(one.cycle)&&2*one.moves<one.cycle;
  const ready=whole&&!one.pending&&one.timing?.words,key=ready?JSON.stringify([one.dots,one.arrows,one.cycle,one.job.prefer.map(word=>word?.join('')??'')]):'';
  if(key===advice.key)return check();
  adviser?.terminate();adviser=null;stopChecking();
  advice={key,list:[],done:!key,why:exploring()?'':fixed&&port.editing()?finds.length?'':'press Explore':!open?'in Edit mode':!one?'draw a graph first':more.length?'only for one flyer':!whole?'not for these moves'
    :one.pending?'waiting…':ready?'':'no timing'};
  if(preview){preview=null;draw();}
  if(key){
    const names=one.nodes.map(i=>graph.nodes[i].name),dots=dotNamesOf(one);
    adviser=new Worker(new URL('./suggester.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
    adviser.onmessage=({data})=>{
      if(data.key!==advice.key)return;
      if(data.found)advice.list.push({...data.found,names,dots});
      if(data.done){advice.done=true;adviser.terminate();adviser=null;}
      showAdvice();check();
    };
    const mine=adviser,failed=()=>{if(mine!==adviser)return;advice.done=true;advice.why='failed';adviser=null;showAdvice();};
    adviser.onerror=failed;
    load().then(module=>mine.postMessage({module,key,graph:{count:one.nodes.length,dots:one.dots,arrows:one.arrows,moves:one.moves,cycle:one.cycle},prefer:one.job.prefer,budget:BUDGET,pl:Math.round(one.pl)}),failed);
  }
  showAdvice();
}
/** The names of the dots of a flyer in the graph. */
function dotNamesOf({from,arrows,dots}){
  return dots.map((_,k)=>graph.arrows[from[arrows.findIndex(({src})=>src===dotNumber(k))]].src);
}
/** The graph after a suggestion: arrows named, new segments named and placed. */
function afterAdvice(one){
  const names=[...one.names],nodes=graph.nodes.map(node=>({...node})),added=[];
  while(names.length<one.count){
    const used=new Set([...nodes.map(node=>node.name),...names]);let name='';
    for(let i=0;!name;i++)if(!used.has(bodyName(i)))name=bodyName(i);
    names.push(name);added.push({name,x:0,y:0});
  }
  const arrows=[...graph.arrows.filter(isLine),...one.arrows.map(({src,dst,kind,moves})=>({src:src<0?one.dots[dotNumber(src)]:names[src],dst:names[dst],kind,moves}))];
  for(const node of added)putBeside(node,nodes,arrows);
  return {nodes,arrows,added:new Set(added.map(node=>node.name))};
}
/** The same for one that was found by exploring; `gone`: segments that it does not have. */
function afterFind(one){
  if(!one.text)return {nodes:graph.nodes,arrows:graph.arrows,added:new Set(),gone:new Set()};
  if(one.seen?.flyer!==flyer||one.seen.graph!==shapeOf(graph)){
    const {own}=graphOfFind(one,flyerOf(one.bytes,port.origin(one.bytes)),flyer,true),has=new Set(own.nodes.map(({name})=>name)),gone=graph.nodes.filter(({name})=>!has.has(name));
    one.seen={flyer,graph:shapeOf(graph),after:{nodes:[...own.nodes,...gone],arrows:own.arrows,added:new Set([...has].filter(name=>!nodeNamed(name))),gone:new Set(gone.map(({name})=>name))}};
  }
  return one.seen.after;
}
let listed=[];
function showAdvice(){
  // While the mouse is on the list nothing in it moves.
  const box=$('suggestions'),editing=port.editing(),shown=plNow(),stay=box.matches(':hover')?listed.filter(one=>advice.list.includes(one)||finds.includes(one)):[];
  const list=listed=[...stay,...ranked().filter(one=>!stay.includes(one))];
  box.replaceChildren(...list.map(one=>{
    const button=document.createElement('button'),built=one.find?one.pl:one.check?.pl;
    button.type='button';button.className=`suggestion${editing?'':' off'}${built?' built':one.check==='busy'?' busy':''}`;
    button.textContent=`${shown??'?'} → ${built??`${plAfter(one)}?`}`;
    button.onmouseenter=()=>{preview=one;draw();};
    button.onmouseleave=()=>{if(preview===one){preview=null;draw();}};
    button.onclick=()=>{button.blur();take(one);};
    return button;
  }));
  showSeeking();
}
/** Makes a suggestion: one undo step. Arrows keep their order, so that the drawing does not jump. A built one brings its flyer. */
function take(one){
  if(!port.editing())return note('Switch to Edit mode to make a suggestion');
  if(one.find){preview=null;takeFind(one);port.edited();return showAdvice();}
  port.remember();
  const {nodes,arrows,added}=afterAdvice(one),key=arrow=>nameOf(arrow),next=new Map(arrows.map(arrow=>[key(arrow),arrow]));
  graph.nodes.push(...nodes.filter(node=>added.has(node.name)));
  graph.arrows=[...graph.arrows.filter(arrow=>next.has(key(arrow))).map(arrow=>({...arrow,moves:next.get(key(arrow)).moves})),
    ...arrows.filter(arrow=>!graph.arrows.some(old=>key(old)===key(arrow)))];
  preview=null;
  const built=one.check?.bytes&&one.check;
  if(built)port.install(built.bytes,{built:{marks:built.marks,names:[...one.names,...added],graph:copyOf(graph)}});
  changed();
  if(built)tell(`Built at PL ${built.pl}`);
}
$('suggestions').onmouseleave=()=>showAdvice();

// ---- Where things are
const toGraph=([x,y])=>[(x-view.x)/view.scale,(y-view.y)/view.scale];
const bounds=nodes=>[Math.min(...nodes.map(node=>node.x)),Math.min(...nodes.map(node=>node.y)),
  Math.max(...nodes.map(node=>node.x)),Math.max(...nodes.map(node=>node.y))];
/** Every arrow with its line and how far that will bend (`goal`): not if it is the only one between its segments, and further if another one runs
 * the same way. */
function lines(nodes=graph.nodes,arrows=graph.arrows){
  const at=new Map(nodes.map(node=>[node.name,[node.x,node.y]])),used=new Map(),between=new Map(),both=({src,dst})=>[src,dst].sort().join('|');
  // One by way of a dot counts too, so that nothing moves when that comes.
  for(const {src,dst} of arrows)for(const from of new Set([src,...bringersOf({arrows},src)])){const pair=both({src:from,dst});between.set(pair,(between.get(pair)||0)+1);}
  return arrows.map(arrow=>{
    const pair=`${arrow.src}>${arrow.dst}`,nth=used.get(pair)||0;used.set(pair,nth+1);
    const goal=between.get(both(arrow))===1?0:nth?2.3:1;
    return {arrow,goal,line:curve(at.get(arrow.src),at.get(arrow.dst),bends.get(arrow)??goal,shown('moves'),[isDot(arrow.src),isDot(arrow.dst)])};
  });
}
/** How far every arrow bends now. That changes smoothly, see `bend`. */
const bends=new WeakMap();
let bending=0; // when they last bent further, 0 if all are where they should be
/** Bends these arrows a part of the way to their goal, and has the rest drawn after that. */
function bend(items){
  const time=performance.now(),part=bending?1-Math.exp((bending-time)/EASE):0;let done=true;
  for(const {arrow,goal} of items){
    const from=bends.get(arrow)??goal,far=goal-from,there=Math.abs(far)<.02;
    bends.set(arrow,there?goal:from+far*part);done&&=there;
  }
  bending=done?0:time;if(!done)draw();
}
function under(point){
  const at=toGraph(point),node=[...graph.nodes].reverse().find(({name,x,y})=>distance(at,[x,y])<=(isDot(name)?DOT+5:R+4));
  if(node)return {node:node.name};
  let best=null,nearest=Math.max(9,9/view.scale);
  for(const {arrow,line} of lines())for(let t=0;t<=1;t+=.04){
    const d=distance(at,line.at(t))-(Math.abs(t-.5)<.03?5:0);if(d<nearest){nearest=d;best=arrow;}
  }
  return best&&{arrow:best};
}
/** Finds out what the mouse points at, and whether that is something else than before. */
function aim(){
  const old=hover,held=grip;grip=mouse&&!press?onGrip(mouse):!!press?.grip;hover=mouse&&!grip&&!press?.mode?under(mouse):null;
  board.style.cursor=grip?'grab':'';
  if(grip!==held)draw();
  if(old?.node===hover?.node&&old?.arrow===hover?.arrow)return false;
  port.point(inFlyer(hover));if(old?.arrow||hover?.arrow)showState();
  return true;
}
// Around several selected segments is a frame with one handle: dragged, it turns and scales them around their middle, clicked it flips them.
const chosen=()=>graph.nodes.filter(({name})=>selection.has(name));
const middleOf=nodes=>{const [left,top,right,bottom]=bounds(nodes);return [(left+right)/2,(top+bottom)/2];};
/** The frame on the board, [left, top, right, bottom], or null. */
function frameAround(){
  if(!port.editing()||preview||press?.mode)return null;
  const nodes=chosen();if(nodes.length<2)return null;
  const [left,top,right,bottom]=bounds(nodes),{x,y,scale}=view,room=R*scale+10;
  return [x+scale*left-room,y+scale*top-room,x+scale*right+room,y+scale*bottom+room+8*scale];
}
/** Its handle: at the upper right corner, but always on the board. */
const gripOf=([,top,right])=>[Math.max(14,Math.min(board.clientWidth-14,right)),Math.max(14,Math.min(board.clientHeight-14,top))];
function onGrip(point){const frame=frameAround();return !!frame&&distance(point,gripOf(frame))<13;}
/** Turns and scales the segments that are held, as the mouse went around and away from their middle. Near a quarter turn it is exactly that. */
function reshape(){
  const {moving,from}=press,[a,b]=middleOf(moving),[x,y]=[view.x+view.scale*a,view.y+view.scale*b],quarter=Math.PI/2;
  let turn=Math.atan2(mouse[1]-y,mouse[0]-x)-Math.atan2(from[1]-y,from[0]-x);const near=Math.round(turn/quarter)*quarter;
  if(Math.abs(turn-near)<.08)turn=near;
  const size=Math.max(.1,distance(mouse,[x,y])/distance(from,[x,y])),[c,s]=[size*Math.cos(turn),size*Math.sin(turn)];
  for(const {node,x,y} of moving)[node.x,node.y]=[a+c*(x-a)-s*(y-b),b+s*(x-a)+c*(y-b)];
}
/** Left becomes right. */
function mirror(){
  const nodes=chosen(),[middle]=middleOf(nodes);
  for(const node of nodes)node.x=2*middle-node.x;
  arranged();
}
/** Segments were put somewhere by hand: the camera does not take them away again. */
function arranged(){
  if($('layout').value==='seen'&&!held()){turning=null;$('hold').setAttribute('aria-pressed','true');saveSettings();note('Locked: the graph no longer follows the camera');}
  placed();
}
/** Whether segments are moved by hand right now. */
const byHand=()=>press?.mode==='move'||press?.mode==='shape';
/** Places the segments of `target`, near where `bodies` are in the flyer, or near where they are now. */
function arrange(target,bodies,how=$('layout').value){
  if(!target.nodes.length)return;
  if(how==='seen'&&bodies)bodies=port.seen(bodies);
  const points=layout(bodies??target.nodes.map(({x,y})=>({z:x,y:-y})),numbered(target),how,(board.clientWidth||1)/(board.clientHeight||1));
  target.nodes.forEach((node,i)=>{[node.x,node.y]=points[i].map(value=>value*SPACING);});
}
/** Per node of a graph where its segment is in the flyer in view; a dot is in the middle of those that it has arrows and lines with. */
function bodiesOfGraph(graph){
  const bodyOf=name=>flyer.bodies[flyer.names.indexOf(name)];
  return graph.nodes.map(({name})=>{
    if(!isDot(name))return bodyOf(name);
    const near=graph.arrows.flatMap(({src,dst})=>src===name?[bodyOf(dst)]:dst===name?[bodyOf(src)]:[]);
    return Object.fromEntries(['x','y','z'].map(axis=>[axis,near.reduce((sum,body)=>sum+body[axis],0)/near.length]));
  });
}
const bodiesHere=()=>bodiesOfGraph(graph);
function arrangeAll(){turning=null;arrange(graph,fresh()?bodiesHere():null);}
/** The view that has the whole graph in it. */
function whole(){
  const [left,top,right,bottom]=bounds(graph.nodes),w=board.clientWidth,h=board.clientHeight;
  const scale=Math.max(.1,Math.min(1.25,(w-30)/(right-left+4*R),(h-30)/(bottom-top+5*R)));
  return {scale,x:w/2-scale*(left+right)/2,y:h/2-4-scale*(top+bottom)/2};
}
function fit(){
  view.moved=false;
  if(graph.nodes.length&&board.clientWidth){Object.assign(view,whole());draw();}
}

// ---- As the camera sees it: while it turns, the segments follow it; once it has been still for a while, they are arranged so that arrows do not cross, in a worker.
const STILL=500,EASE=70,CLOSE=35; // ms; EASE: how fast things glide to their place; CLOSE: how closely they follow while the camera turns
/** {nodes, goal: where they go, settled: that is for good, at: the time of the last frame or 0, still: since when the camera is, timer} */
let turning=null;
/** Whether the graph stays as it is while the camera turns. */
const held=()=>$('layout').value==='seen'&&$('hold').getAttribute('aria-pressed')==='true';
let arranger=null,arrangement=0;
function turned(){
  if($('layout').value!=='seen'||held()||byHand()||!board.clientWidth||!fresh()||graph.nodes.length<2)return;
  const bodies=bodiesHere(),seen=port.seen(bodies),n=bodies.length,mean=(list,axis)=>list.reduce((sum,one)=>sum+one[axis],0)/n;
  const [x,y,z]=['x','y','z'].map(axis=>mean(bodies,axis)),wide=Math.sqrt(bodies.reduce((sum,b)=>sum+(b.x-x)**2+(b.y-y)**2+(b.z-z)**2,0)/n)||1;
  const scale=.6*Math.sqrt(n)*SPACING/wide,right=mean(seen,'z'),up=mean(seen,'y');
  if(turning?.nodes!==graph.nodes)turning={nodes:graph.nodes,at:0};
  Object.assign(turning,{goal:seen.map(({z,y})=>[(z-right)*scale,(up-y)*scale]),settled:false});
  arrangement++;turning.still=performance.now();clearTimeout(turning.timer);waitForStill(turning,seen);
  follow();
}
function waitForStill(mine,seen){
  mine.timer=setTimeout(()=>{
    if(port.dragging())mine.still=performance.now();
    if(performance.now()-mine.still<STILL)waitForStill(mine,seen);
    else if($('auto-tidy').checked)arrangeSeen(seen);
    else if(turning===mine){mine.settled=true;follow();}
  },100);
}
function arrangeSeen(seen){
  if(turning?.nodes!==graph.nodes)return;
  if(!arranger){
    arranger=new Worker(new URL('./arranger.js?v=__GRAPH_HASH__',import.meta.url),{type:'module'});
    arranger.onmessage=({data:{job,points}})=>{
      if(job!==arrangement||turning?.nodes!==graph.nodes)return;
      Object.assign(turning,{goal:points.map(point=>point.map(value=>value*SPACING)),settled:true});follow();
    };
  }
  arranger.postMessage({job:arrangement,nodes:seen,edges:numbered(graph),how:'seen',wide:board.clientWidth/board.clientHeight});
}
/** Every frame a part of the way, until they are there. */
function follow(){
  if(turning.at)return;
  const mine=turning;mine.at=performance.now();
  requestAnimationFrame(function step(){
    if(turning!==mine)return;
    if(graph.nodes!==mine.nodes||byHand()){turning=null;clearTimeout(mine.timer);turned();return;}
    const time=performance.now(),part=1-Math.exp((mine.at-time)/(mine.settled?EASE:CLOSE));mine.at=time;let far=0;
    const go=(one,axis,to)=>{far=Math.max(far,Math.abs(to-one[axis]));one[axis]+=(to-one[axis])*part;};
    mine.nodes.forEach((node,i)=>{go(node,'x',mine.goal[i][0]);go(node,'y',mine.goal[i][1]);});
    if(!view.moved){const to=whole();for(const axis of ['x','y'])go(view,axis,to[axis]);view.scale+=(to.scale-view.scale)*part;}
    if(aim()||!shift())draw();
    if(far>.3)requestAnimationFrame(step);
    else{mine.at=0;if(mine.settled){turning=null;port.save();}}
  });
}
let tidied=''; // what the last Tidy made: once more would only shuffle it
/** Untangles the graph as it is drawn: what is left or above stays there, whatever the layout or the camera, and so does its middle. */
function tidy(){
  if(graph.nodes.length<2)return;
  if(tidied===write(graph)){fit();return;}
  const from=copyOf(graph).nodes;
  turning=null;arrange(graph,null,'seen');
  const nodes=graph.nodes,middle=(list,axis)=>list.reduce((sum,node)=>sum+node[axis],0)/list.length;
  for(const axis of ['x','y']){const off=middle(from,axis)-middle(nodes,axis);for(const node of nodes)node[axis]+=off;}
  const to=copyOf(graph).nodes;tidied=write(graph);
  placed();if(!view.moved)fit();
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
function draw(){frame||=requestAnimationFrame(()=>{frame=0;painting={fresh:fresh()};try{paint();}finally{painting=null;}});}
/** What the last paint drew, if it can be moved: {layer, nodes, arrows: per arrow its line and its number, bodies: per node its elements and where it was}. */
let painted=null;
/** Only moves what is drawn to where the segments are now, which is much faster than to draw it anew. False if that is not enough. */
function shift(){
  if(frame||press||painted?.nodes!==graph.nodes||painted.arrows.length!==graph.arrows.length)return false;
  painted.layer.setAttribute('transform',`translate(${view.x} ${view.y}) scale(${view.scale})`);
  lines().forEach(({line},i)=>{
    const [path,count]=painted.arrows[i],[x,y]=line.at(.5);
    path.setAttribute('d',line.d);count?.setAttribute('x',x);count?.setAttribute('y',y+4);
  });
  for(const {node,x,y,parts} of painted.bodies)for(const part of parts)part.setAttribute('transform',`translate(${node.x-x} ${node.y-y})`);
  return true;
}
/** The cycle from left to right: a move fills the tick it starts at and the next. With `by` (tick → arrows), a move is blue if pushed,
 * red if pulled, both if both; with `mine`, the moves of that arrow stand out and the others fade. */
function bar(parent,x,y,word,by,mine){
  const wide=2*R/word.length,n=word.length;
  for(let t=0;t<n;t++){
    const start=word[t]?t:word[(t+n-1)%n]?(t+n-1)%n:-1;
    if(start<0){el('rect',{x:x-R+t*wide,y,width:wide+.2,height:3,class:'rest'},parent);continue;}
    const arrows=by?.get(start)??[],kinds=[...new Set(arrows.map(({kind})=>kind))].sort();
    const own=mine&&arrows.some(sameArrow(mine)),fade=mine&&!own;
    const tall=own?5:3,top=own?y-1:y;
    if(!kinds.length)el('rect',{x:x-R+t*wide,y:top,width:wide+.2,height:tall,class:classes('move',fade&&'fade')},parent);
    else kinds.forEach((kind,k)=>el('rect',{x:x-R+t*wide,y:top+k*tall/kinds.length,width:wide+.2,height:tall/kinds.length,class:classes('move',kind,fade&&'fade')},parent));
  }
}
const classes=(...names)=>names.filter(Boolean).join(' ');
function paint(){
  board.replaceChildren();arrowHeads(board);
  const {x,y,scale}=view,editing=port.editing(),mark=hover??told??(editing?null:marked);
  const layer=el('g',{transform:`translate(${x} ${y}) scale(${scale})`},board),labels=el('g');
  const target=press?.mode==='arrow'?press.over:null;
  const purple=new Set(!mark?[]:mark.arrow?[mark.arrow.src,...bringersOf(graph,mark.arrow.src),mark.arrow.dst]:[mark.node]);
  const lit=arrow=>!!mark&&(mark.arrow?sameArrow(mark.arrow)(arrow)||isLine(arrow)&&arrow.dst===mark.arrow.src:arrow.src===mark.node||arrow.dst===mark.node);
  const facts=new Map(segmentsOf(graph).map(({name})=>[name,factsOf(name)??{}])),heaviest=Math.max(...[...facts.values()].map(one=>Math.round(one.load??0)));
  const heavy=shown('limit')?[...facts.keys()].filter(name=>facts.get(name).load!==undefined&&Math.round(facts.get(name).load)===heaviest):[];
  const long=new Set(heavy.filter(name=>facts.get(name).length>1)),stretched=stretching(long),live=played();
  const who=new Map(); // segment → tick → the arrows that start a move of it then
  if(shown('moves'))for(const arrow of graph.arrows)for(const t of arrowFacts(arrow)?.ticks??[]){
    if(!who.has(arrow.dst))who.set(arrow.dst,new Map());
    const at=who.get(arrow.dst);if(!at.has(t))at.set(t,[]);at.get(t).push(arrow);
  }
  // A suggestion that the mouse points at: what it adds glows, what it takes away fades.
  const after=preview&&(preview.find?afterFind(preview):afterAdvice(preview)),nodes=after?after.nodes:graph.nodes;
  const old=new Map(graph.arrows.map(arrow=>[nameOf(arrow),arrow])),draft=press?.mode==='arrow'?press.draft:null;
  // The others make room for a dragged arrow as soon as it can be attached; if it is there already, the dragged one goes where that is.
  if(draft)Object.assign(draft,{dst:target,kind:target&&isDot(target)?'line':press.kind});
  const more=after?after.arrows.filter(arrow=>!old.has(nameOf(arrow))):target&&!old.has(nameOf(draft))?[draft]:[],all=[...graph.arrows,...more];
  const goals=lines(nodes,all);
  if(draft&&!more.length)goals.push({arrow:draft,goal:target?goals.find(({arrow})=>sameArrow(draft)(arrow)).goal:0});
  bend(goals);
  let drawn=lines(nodes,all).filter(({arrow})=>arrow!==draft).map(item=>({...item,status:''}));
  if(after){
    const next=new Map(after.arrows.map(arrow=>[nameOf(arrow),arrow]));
    drawn=drawn.map(({arrow,line})=>{
      const was=old.get(nameOf(arrow)),is=next.get(nameOf(arrow));
      return {arrow:is??arrow,line,status:!was?'added':!is?'gone':is.moves!==was.moves?'changed':''};
    });
  }
  const longer=lengthening(after?null:hover);
  painted=after?null:{layer,nodes,arrows:[],bodies:[]};
  drawn.forEach(({arrow,line,status})=>{
    const extra=longer.arrows.get(nameOf(arrow));
    const {flyer:one,at,waiting}=now.byArrow.get(nameOf(arrow))??{},[a,b]=line.at(.5),on=(lit(arrow)||extra)&&'on',more=!after&&live!==null&&arrowFacts(arrow);
    const path=el('path',{d:line.d,class:classes('arrow',arrow.kind,on,!fresh()&&(one?.open?.has(at)&&'open'),!fresh()&&waiting&&'waiting',!after&&oddness(arrow)&&'odd',editing&&hover?.arrow===arrow&&'hover',
      !after&&stretched.has(arrow)&&'stretch',live!==null&&more?.ticks.includes(live)&&'firing',status),
      'stroke-width':strokeWidth(arrow.moves),...!isLine(arrow)&&{'marker-end':`url(#arrow-${arrow.kind})`}},layer);
    if(isLine(arrow)){painted?.arrows.push([path]);return;}
    const count=el('text',{x:a,y:b+4,class:classes('count',on,(status==='added'||status==='changed')&&'changed',extra&&'longer')},labels);
    count.textContent=extra?`+${extra}`:`${!after&&varies(arrow)?'~':''}${rounded(arrow.moves)}`;painted?.arrows.push([path,count]);
  });
  if(draft){
    const from=nodeNamed(press.item.node),to=target&&nodeNamed(target),onto=press.onto&&lines().find(({arrow})=>arrow===press.onto).line.at(.5);
    const end=to?[to.x,to.y]:onto??toGraph(mouse),line=onto||target&&isDot(target);
    if(onto)el('circle',{cx:end[0],cy:end[1],r:DOT,class:'dot draft'},layer);
    if(!to&&press.fresh)el('circle',{cx:end[0],cy:end[1],r:R,class:'draft'},layer);
    if(distance([from.x,from.y],end)>R+6){
      const dots=[isDot(from.name),!!line],d=to||onto||press.fresh?curve([from.x,from.y],end,bends.get(draft),shown('moves'),dots).d:`M${from.x},${from.y} L${end}`;
      el('path',{d,class:`arrow draft ${line?'line':press.kind}`,...!line&&{'marker-end':`url(#arrow-${press.kind})`}},layer);
    }
  }
  nodes.forEach(node=>{
    if(isDot(node.name)){
      const part=el('circle',{cx:node.x,cy:node.y,r:DOT,class:classes('dot',purple.has(node.name)&&'on',editing&&selection.has(node.name)&&'selected',(purple.has(node.name)||target===node.name)&&'picked',after?.gone?.has(node.name)&&'gone')},layer);
      painted?.bodies.push({node,x:node.x,y:node.y,parts:[part]});return;
    }
    const {load,sure,length,word,missing,waiting,possible}=facts.get(node.name)??{},here=hover?.node===node.name,on=purple.has(node.name)&&'on';
    const limits=heavy.includes(node.name),moving=live!==null&&word?.[live],known=load!==undefined;
    const group=el('g',{class:classes('body',on,editing&&selection.has(node.name)&&'selected',(on||target===node.name)&&'picked',limits&&'heaviest',waiting&&'waiting',moving&&'moving',
      draft&&node.name!==press.item.node&&!fits(press.item.node,node.name,press.kind)&&'unfit',
      after?.added.has(node.name)&&'added',after?.gone?.has(node.name)&&'gone')},layer);
    const beside=el('g',{},labels);painted?.bodies.push({node,x:node.x,y:node.y,parts:[group,beside]});
    el('circle',{cx:node.x,cy:node.y,r:R},group);
    el('text',{x:node.x,y:node.y+(known?-1:5),class:'name'},group).textContent=node.name;
    if(known)el('text',{x:node.x,y:node.y+12,class:'load'},group).textContent=`${Math.round(load)}${sure?'':'?'}`;
    if(known&&possible!==undefined&&shown('possible')&&Math.round(possible)!==Math.round(load))
      el('text',{x:node.x+R+3,y:node.y-R+6,class:'possible'},beside).textContent=`${Math.round(possible)}?`;
    if(locked.has(node.name))el('path',{d:`M${node.x-R-6},${node.y-R+3} h10 v8 h-10 z m2,0 v-3 a3,3 0 0 1 6,0 v3`,class:'lock'},beside);
    const bars=word&&shown('moves');
    if(bars){
      const by=who.get(node.name),mine=mark?.arrow&&mark.arrow.dst===node.name?mark.arrow:null;
      const top=node.y+R+5;
      el('rect',{x:node.x-R-1.5,y:top-1.5,width:2*R+3,height:6,class:'behind'},group);
      bar(group,node.x,top,word,by,mine);
      if(live!==null)el('rect',{x:node.x-R+live*2*R/word.length-.5,y:top-2,width:1.5,height:7,class:'now'},group);
    }
    const blocks=longer.nodes.get(node.name),text=[missing,blocks?`+${blocks}`:(here||shown('length'))&&length>1&&`length ${length}`].filter(Boolean).join(' · ');
    if(text)el('text',{x:node.x,y:node.y+R+(bars?21:15),class:classes('below',on,missing?'warning':blocks&&'longer')},beside).textContent=text;
  });
  layer.append(labels);
  const sides={back:[['← back',14,22,'start'],['front →',board.clientWidth-14,22,'end']],up:[['↑ front',14,22,'start'],['↓ back',14,board.clientHeight-14,'start']]}[$('layout').value];
  if(sides&&graph.nodes.length>1&&!pureRing(graph.nodes.length,numbered(graph)))for(const [text,x,y,anchor] of sides)
    el('text',{x,y,class:'side-name',style:`text-anchor:${anchor}`},board).textContent=text;
  const frame=frameAround(),handle=press?.mode==='shape'?mouse:frame&&gripOf(frame);
  if(frame)el('rect',{x:frame[0],y:frame[1],width:frame[2]-frame[0],height:frame[3]-frame[1],class:'frame'},board);
  if(handle){
    const here=grip&&'here',[x,y]=handle;
    if(!frame){const [a,b]=middleOf(press.moving);el('path',{d:`M${view.x+view.scale*a},${view.y+view.scale*b} L${x},${y}`,class:'frame'},board);}
    el('circle',{cx:x,cy:y,r:10,class:classes('grip',here),title:'Drag: turn and scale · Click: flip'},board);
    el('path',{d:'M-4,2.5 A4.5,4.5 0 1 1 4,2.5 M1,3 L4.4,3 L4.6,-.4',transform:`translate(${x} ${y})`,class:classes('sign',here)},board);
  }
  if(press?.mode==='box'){
    const [a,b]=press.from,[c,d]=mouse;
    el('rect',{x:Math.min(a,c),y:Math.min(b,d),width:Math.abs(c-a),height:Math.abs(d-b),class:'box'},board);
  }
  board.setAttribute('class',classes(mark&&(!editing||told)&&'focused',hover&&'aim',press?.mode==='pan'&&'panning',press?.mode==='move'&&'moving'));
}

// ---- Mouse. Arrows pull with the right button, or while S (sticky) is held.
let sticky=false;
const kindOf=button=>button===2||sticky?'pull':'push';
const place=event=>{const box=board.getBoundingClientRect();return [event.clientX-box.left,event.clientY-box.top];};
board.addEventListener('pointerdown',event=>{
  if(press)return;
  mouse=place(event);
  const took=port.choose(),held=onGrip(mouse);
  if(took?.pulls)holdSticky(true);
  press={button:event.button,id:event.pointerId,from:mouse,took:!!took,grip:held,item:!held&&under(mouse)||{},shift:event.shiftKey,add:event.ctrlKey||event.metaKey,mode:null};
  board.setPointerCapture(event.pointerId);
});
board.addEventListener('mousedown',event=>{if(event.button===1)event.preventDefault();}); // no autoscroll
board.addEventListener('contextmenu',event=>event.preventDefault());
function startDrag(){
  const {button,item,shift,add,grip}=press;
  if(grip&&button===0){press.moving=chosen().map(node=>({node,x:node.x,y:node.y}));press.mode='shape';return;}
  if(!port.editing()||button===1||(!item.node&&(button===2||!(shift||add)))){press.mode='pan';press.view={...view};}
  else if(!item.node){press.mode='box';press.before=add?new Set(selection):new Set();}
  else if(button===0&&(shift||(selection.size>1&&selection.has(item.node)))){
    press.mode='move';
    const names=selection.has(item.node)?selection:new Set([item.node]);
    press.moving=graph.nodes.filter(node=>names.has(node.name)).map(node=>({node,x:node.x,y:node.y}));
  }else{press.mode='arrow';press.kind=kindOf(button);press.draft={src:item.node};bends.set(press.draft,0);}
}
board.addEventListener('pointermove',event=>{
  const came=!mouse;
  mouse=place(event);
  if(!press){if(aim()||came)draw();return;}
  const dx=mouse[0]-press.from[0],dy=mouse[1]-press.from[1];
  if(!press.mode){if(Math.hypot(dx,dy)<5)return;startDrag();aim();}
  if(press.mode==='pan')Object.assign(view,{x:press.view.x+dx,y:press.view.y+dy,moved:true});
  else if(press.mode==='box'){
    const [a,b]=toGraph(press.from),[c,d]=toGraph(mouse),inside=(value,from,to)=>value>=Math.min(from,to)&&value<=Math.max(from,to);
    selection=new Set([...press.before,...graph.nodes.filter(({x,y})=>inside(x,a,c)&&inside(y,b,d)).map(node=>node.name)]);
  }else if(press.mode==='shape')reshape();
  else if(press.mode==='move'){
    for(const {node,x,y} of press.moving){node.x=x+dx/view.scale;node.y=y+dy/view.scale;}
  }else{
    const {node:to,arrow}=under(mouse)??{},from=press.item.node;
    press.over=to&&canJoin(from,to)?to:null;press.onto=canShare(from,arrow)?arrow:null;press.fresh=!to&&!press.onto&&onBoard();
  }
  draw();
});
const onBoard=()=>mouse[0]>=0&&mouse[1]>=0&&mouse[0]<=board.clientWidth&&mouse[1]<=board.clientHeight;
function click({button,item,shift,add,grip,took}){
  if(button===1)return;
  if(grip)return button===0&&mirror();
  if(!port.editing()){if(button===0)port.pick(inFlyer(item.node||item.arrow?item:null));return;}
  if(took&&(item.arrow||button===2||(item.node?add:shift)))return; // the click that chooses this half changes nothing
  const kind=kindOf(button);
  if(item.arrow&&shift)return button===0&&fillMoves(item.arrow);
  if(item.arrow&&!add)return setMoves(item.arrow,item.arrow.moves+(button===2?-1:1));
  if(item.node?add&&!shift:shift&&selection.size)return extend(item.node,kind);
  if(button===2&&!shift)return item.node&&remove(new Set([item.node]));
  if(item.node){
    if(!shift)selection=new Set([item.node]);
    else if(!selection.delete(item.node))selection.add(item.node);
  }else selection=new Set();
  draw();
}
board.addEventListener('pointerup',event=>{
  if(!press)return;
  mouse=place(event);
  const ended=press;press=null;
  if(!ended.mode)click(ended);
  else if(ended.mode==='arrow'&&ended.onto){port.remember();share(ended.item.node,ended.onto);changed();}
  else if(ended.mode==='arrow'&&(ended.over||ended.fresh)){
    port.remember();
    const to=ended.over??addNode(toGraph(mouse));
    connect([ended.item.node],to,ended.kind);
    const made=graph.arrows.at(-1);if(!bends.has(made))bends.set(made,bends.get(ended.draft)); // it goes on bending
    if(!ended.over)selection=new Set([to]);
    changed();
  }
  else if(ended.mode==='move'||ended.mode==='shape')arranged();
  if(!over)mouse=null;
  aim();draw();
});
function cancel(){
  if(!press)return false;
  const {mode,moving,before}=press;press=null;
  if(mode==='move'||mode==='shape'){for(const {node,x,y} of moving){node.x=x;node.y=y;}}
  if(mode==='box')selection=before;
  aim();draw();return true;
}
board.addEventListener('pointercancel',cancel);
board.addEventListener('pointerenter',()=>{over=true;});
board.addEventListener('pointerleave',()=>{over=false;if(!press){mouse=null;aim();draw();}});
board.addEventListener('dblclick',event=>{
  if(!port.editing())return fit();
  mouse=place(event);if(event.shiftKey||event.ctrlKey||event.metaKey||onGrip(mouse)||under(mouse))return;
  port.remember();selection=new Set([addNode(toGraph(mouse))]);changed();
});
board.addEventListener('wheel',event=>{
  event.preventDefault();
  mouse=place(event);
  const pixels=event.deltaY*(event.deltaMode===1?16:event.deltaMode===2?board.clientHeight:1);
  const scale=Math.max(.1,Math.min(4,view.scale*Math.exp(-pixels*(event.ctrlKey?.01:.0015)))),ratio=scale/view.scale;
  Object.assign(view,{scale,x:mouse[0]-(mouse[0]-view.x)*ratio,y:mouse[1]-(mouse[1]-view.y)*ratio,moved:true});aim();draw();
},{passive:false});

// ---- Keys act on what the mouse points at, as in an inventory.
function dropHovered(){
  if(hover?.arrow)remove(new Set(),hover.arrow);
  else if(hover?.node&&!selection.has(hover.node))remove(new Set([hover.node]));
  else remove(new Set(selection));
}
/** Locks what the mouse points at or what is selected, or lets go of it. */
function lockHovered(){
  const names=(hover?.node&&!selection.has(hover.node)?[hover.node]:[...selection]).filter(name=>!isDot(name)),on=names.some(name=>!locked.has(name));
  if(!names.length)return;
  for(const name of names)if(on)locked.add(name);else locked.delete(name);
  finds=[];again();refresh();port.edited();
}
function holdSticky(held){
  if(sticky===held)return;
  sticky=held;
  if(press?.mode==='arrow'){press.kind=kindOf(press.button);draw();}
}
document.addEventListener('keyup',event=>{if(event.key.toLowerCase()==='s')holdSticky(false);});
window.addEventListener('blur',()=>holdSticky(false));
const keys={q:dropHovered,delete:dropHovered,backspace:dropHovered,f:()=>{if(hover?.arrow)flip(hover.arrow);},
  z:()=>port.undo(),y:()=>port.redo(),t:()=>tidy(),p:lockHovered,escape:()=>{if(!cancel()){selection=new Set();draw();}}};
/** Whether the key was for the graph. */
function key(event){
  if(!active())return false;
  const name=event.key.toLowerCase(),control=event.ctrlKey||event.metaKey;
  if(!port.editing()){
    if(name==='t'&&!control&&!event.altKey){tidy();return true;}
    if(name!=='escape')return false;
    port.pick(null);return true;
  }
  if(name==='s'&&!control&&!event.altKey){holdSticky(true);return true;}
  if(press&&name!=='escape')return false;
  if(control&&name==='a'){event.preventDefault();selection=new Set(graph.nodes.map(node=>node.name));draw();return true;}
  if(control&&(name==='z'||name==='y')){event.preventDefault();if(name==='y'||event.shiftKey)port.redo();else port.undo();return true;}
  if(control||event.altKey||!keys[name])return false;
  event.preventDefault();keys[name]();return true;
}

// ---- Buttons
$('undo').onclick=()=>{port.undo();$('undo').blur();};
$('tidy').onclick=()=>{tidy();$('tidy').blur();};
$('build').onchange=()=>{
  saveSettings();$('build').blur();
  if($('build').checked)wantFlyer();else if(make.busy||wish)stopBuilding();
};
$('may').onchange=()=>{saveSettings();$('may').blur();finds=[];again();wantAdvice();};
$('effort').oninput=showEffort;
$('effort').onchange=()=>{ // what could not be built is tried again; a search that goes on takes it over
  saveSettings();$('effort').blur();stopChecking();inVain=null;
  for(const one of advice.list)if(one.check?.failed)delete one.check;
  showAdvice();check();
};
$('explore').onclick=()=>{$('explore').blur();seek(false);};
$('auto').onclick=()=>{$('auto').blur();seek(true);};
$('layout').onchange=()=>{saveSettings();$('layout').blur();$('hold').disabled=$('layout').value!=='seen';arrangeAll();fit();};
$('auto-tidy').onchange=()=>{saveSettings();$('auto-tidy').blur();turned();};
$('hold').onclick=()=>{$('hold').setAttribute('aria-pressed',String(!held()));$('hold').blur();saveSettings();turned();};
for(const name in FIELDS){
  const field=$(name);let remembered=false; // one undo step per visit to the field
  field.onfocus=()=>{remembered=false;};
  field.oninput=()=>{
    const number=field.valueAsNumber,value=number>0?number:null;
    if(value===graph[name])return;
    if(!remembered)port.remember();
    remembered=true;graph[name]=value;changed();
  };
  field.onkeydown=event=>{
    if(event.key==='Enter'||event.key==='Escape')return field.blur();
    // Step from what an empty field stands for, not from 0.
    if(!field.value&&/^Arrow(Up|Down)$/.test(event.key))field.value=now.flyers.length?FIELDS[name](now.flyers[0]):'';
  };
}
function saveSettings(){
  try{localStorage.setItem(SETTINGS,JSON.stringify({build:$('build').checked,may:$('may').value,effort:effort(),autoTidy:$('auto-tidy').checked,held:$('hold').getAttribute('aria-pressed')==='true',without:[...without],arranged:$('layout').value,version:SHOWN_VERSION,show:Object.fromEntries(SHOWS.map(name=>[name,shown(name)]))}));}
  catch{/* Storage is optional. */}
}
try{
  const {build,arranged:how,version,keep,may=keep===false?'any':'keep',held=false,autoTidy=false,effort:times=1,without:off=[],show={}}=JSON.parse(localStorage.getItem(SETTINGS));
  $('may').value=may;if(!$('may').value)$('may').value='keep';$('effort').value=Math.log2(times)||0;showEffort();$('hold').setAttribute('aria-pressed',String(held===true));$('auto-tidy').checked=autoTidy===true;
  for(const [name] of BLOCKS)if(off.includes(name))without.add(name);$('build').checked=build!==false&&build!=='off';
  if(how)$('layout').value=how;if(!$('layout').value)$('layout').value='seen';
  if(version===SHOWN_VERSION)for(const name of SHOWS)if(typeof show[name]==='boolean')$(`show-${name}`).checked=show[name];
}catch{/* As in the page. */}
$('hold').disabled=$('layout').value!=='seen';
$('blocks').append(...blockButtons);showBlocks();
for(const name of SHOWS)$(`show-${name}`).onchange=()=>{saveSettings();$(`show-${name}`).blur();draw();};
now=base=measure(graph,null);showFacts();
let size=[board.clientWidth,board.clientHeight]; // the point in the middle stays there when the board changes size
new ResizeObserver(()=>{
  const now=[board.clientWidth,board.clientHeight];
  if(view.moved&&size[0]&&now[0]){view.x+=(now[0]-size[0])/2;view.y+=(now[1]-size[1])/2;}
  size=now;examine();if(view.moved)draw();else fit();
}).observe(board);

return {
  show,key,examine,turned,
  /** Whether the graph has the keys. */
  focus(is){focused=is;if(!is)holdSticky(false);},
  facts:showFacts,
  /** The most blocks that every piston of the flyer in these bytes moves, by its number, or null: that is not known yet. */
  loads(bytes){
    if(!flyer||!sameBytes(bytes,flyer.bytes))return null;
    examine(true);return flyer.found?.pistonLoads??null;
  },
  /** The flyer in view has played up to this tick. */
  at(now){const was=played();tick=now;if(played()!==was)draw();},
  /** The heaviest move of the flyer in view, {piston, blocks, pull}, and its arrow lights up; or null: not known yet. Without `on` that ends. */
  heaviest(on){
    const top=on&&flyer?.found?.top||null,edge=top&&fresh()&&flyer.found.edges.find(({kind,pistons})=>kind===(top.pull?'pull':'push')&&pistons.includes(top.piston));
    told=edge?inGraph({arrow:edge}):null;draw();return top;
  },
  /** Marks a body or arrow of the flyer, or nothing. */
  mark(item){marked=inGraph(item);draw();},
  /** The graph and the flyer in view as they are, for show(bytes,{saved}). */
  snapshot:()=>({graph:copyOf(graph),flyer,drawing}),
  /** The same as plain data, and back. */
  save:()=>flyer&&{graph:write(graph),names:flyer.names,own:flyer.built?write(flyer.graph):null,follow:flyer.graph?!flyer.built&&fresh():flyer.follow,locked:[...locked]},
  load(bytes,origin,{graph,names,own,follow,locked=[]}){
    const flyer=flyerOf(bytes,origin);
    if(names.length!==flyer.names.length)throw Error('A graph of another flyer');
    Object.assign(flyer,{names,follow},own?{graph:read(own),built:true}:{});
    if(own)flyer.shape=shapeOf(flyer.graph);
    return {graph:read(graph),flyer,locked};
  },
  /** Edit mode began or ended. */
  mode(){selection=new Set();later=null;if(!port.editing()&&make.busy&&make.hasFlyer)settle();if(!port.editing()&&scout.busy)stopSeeking();aim();showFacts();draw();wantAdvice();showAdvice();},
};
}
