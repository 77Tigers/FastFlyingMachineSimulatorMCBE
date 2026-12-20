import test from 'node:test';
import assert from 'node:assert/strict';
import {identify,movesOf,applyMoves} from './blocks.js';
import {recorder} from './cycle.js';
import {mainRing,bodiesOf} from './view.js';
import {flyersOf,usualCycle} from './estimate.js';
import {read,write} from './text.js';
import {suggest,SUGGESTERS,factsOf,randomChanges,describe} from './suggest.js';
import {serializeFlyer} from '../flyer-io.js';

const SLIME=1,HONEY=2,PISTON=9,ARM=10,MOVING=16;
const piston=({sticky=false,direction=0,state=0}={})=>PISTON|direction<<5|(sticky?256:0)|state<<10;
const flyer=(cells,lists={})=>({phaseX:0,phaseZ:0,rngState:0n,pushLimit:12,
  cells:new Map(Object.entries(cells)),pistonLists:new Map(Object.entries(lists))});

test('bodies are connected pieces of one material, named back to front',()=>{
  const {at,bodies,bodyOf}=identify(flyer({'5,0,0':SLIME,'6,0,0':SLIME,'7,0,0':HONEY,'0,0,0':SLIME,'1,0,0':piston(),'2,0,0':ARM}));
  assert.deepEqual(bodies.map(body=>[body.name,body.material,body.members.length]),[['A','slime',1],['B','slime',2],['C','honey',1]]);
  assert.equal(at.has('2,0,0'),false);
  assert.equal(bodyOf[at.get('6,0,0')],1);
  assert.equal(bodyOf[at.get('1,0,0')],-1);
});

test('pushes and pulls are read from pistons in states 1 and 3, and can be undone',()=>{
  const pushed=movesOf(flyer({'0,0,0':piston({state:1}),'1,0,0':ARM,'2,0,0':SLIME|MOVING,'3,0,0':SLIME|MOVING},{'0,0,0':['2,0,0','3,0,0']}),[10,0,0]);
  assert.deepEqual(pushed,[{piston:'10,0,0',pull:false,from:['11,0,0','12,0,0'],to:['12,0,0','13,0,0']}]);
  const pulled=movesOf(flyer({'5,0,0':piston({sticky:true,direction:1,state:3}),'4,0,0':SLIME|MOVING},{'5,0,0':['4,0,0']}));
  assert.deepEqual(pulled,[{piston:'5,0,0',pull:true,from:['3,0,0'],to:['4,0,0']}]);
  assert.deepEqual(movesOf(flyer({'0,0,0':piston({state:2})},{'0,0,0':['2,0,0']})),[]);
  const at=new Map([['11,0,0',0],['12,0,0',1]]);
  applyMoves(at,pushed);assert.deepEqual([...at],[['12,0,0',0],['13,0,0',1]]);
  applyMoves(at,pushed,true);assert.deepEqual(new Map([...at].sort()),new Map([['11,0,0',0],['12,0,0',1]]));
});

for(const cycle of [4,5])test(`a push counts for the body that brought the piston, cycle ${cycle}`,()=>{
  // Every cycle: body A (and the piston on it) moves at tick 0, the piston pushes B at tick 2.
  const A=SLIME,B=HONEY,width=1000;
  const frame=(a,b,cells={},lists={})=>serializeFlyer(flyer({'0,0,0':SLIME,[`${a},1,0`]:A,[`${b},0,0`]:B,
    [`${width},3,0`]:piston(),...cells},lists)).bytes;
  const p=a=>`${a},0,1`,start=frame(5,9,{[p(5)]:piston(),'0,5,5':piston()});
  const record=recorder(start);
  let a=5,b=9;
  for(let tick=0;tick<600;tick++){
    let cells={[p(a)]:piston(),'0,5,5':piston()},lists={};
    if(tick%cycle===0){a++;cells={[p(a)]:piston()|MOVING,'0,5,5':piston({state:1})};lists={'0,5,5':[`${a},1,0`,p(a)]};}
    if(tick%cycle===2){b++;cells={[p(a)]:piston({state:1}),'0,5,5':piston()};lists={[p(a)]:[`${b},0,0`]};}
    record.record(frame(a,b,cells,lists),[0,0,0]);
  }
  const graph=record.graph();
  assert.equal(graph.cycle,cycle);
  const names=graph.edges.map(({src,dst,kind,moves})=>[graph.nodes[src].material,graph.nodes[dst].material,kind,moves]);
  assert.deepEqual(names,[['slime','honey','push',1]]);
  assert.deepEqual(graph.nodes.map(node=>node.load),[0,2,1]);
});

test('one pull that moves two bodies gives an arrow to each',()=>{
  // Every 4 ticks: C moves with the sticky piston on it, which then pulls A and B together.
  const sticky=state=>piston({sticky:true,direction:1,state}),far='1000,3,0';
  const frame=(ab,c,cells={},lists={})=>serializeFlyer(flyer({'0,0,0':SLIME,[far]:piston(),'0,5,5':piston(),
    [`${ab},0,0`]:SLIME,[`${ab},1,0`]:HONEY,[`${c},0,3`]:SLIME,[`${c},0,4`]:sticky(0),...cells},lists)).bytes;
  let ab=5,c=9;
  const record=recorder(frame(ab,c));
  for(let tick=0;tick<600;tick++){
    let cells={},lists={};
    if(tick%4===0){c++;cells={'0,5,5':piston({state:1})};lists={'0,5,5':[`${c},0,3`,`${c},0,4`]};}
    if(tick%4===2){ab++;cells={[`${c},0,4`]:sticky(3)};lists={[`${c},0,4`]:[`${ab},0,0`,`${ab},1,0`]};}
    record.record(frame(ab,c,cells,lists),[0,0,0]);
  }
  const {nodes,edges}=record.graph();
  assert.deepEqual(edges.map(({src,dst,kind,moves})=>[nodes[src].x,nodes[dst].material,kind,moves]).sort(),
    [[9,'honey','pull',1],[9,'slime','pull',1]]);
  assert.deepEqual(edges[0].pistons,edges[1].pistons);
});

test('the main ring is the longest loop of arrows, and an arrow marks both its ends',()=>{
  const arrow=(src,dst,moves=1)=>({src,dst,moves});
  // 1 -> 2 -> 3 -> 4 -> 1 with a short cut 3 -> 1, a two-way pair 4 <-> 5 and a loose end 0.
  const ring=mainRing(6,[arrow(1,2),arrow(2,3),arrow(3,4),arrow(4,1),arrow(3,1,9),arrow(4,5),arrow(5,4),arrow(2,0)]);
  assert.deepEqual(ring,[1,2,3,4]);
  assert.deepEqual(mainRing(3,[arrow(0,1),arrow(1,2)]),[]);
  assert.deepEqual([bodiesOf(null),bodiesOf({body:3}),bodiesOf({arrow:arrow(3,1)})],[[],[3],[3,1]]);
});

const ring=(count,kind,moves)=>Array.from({length:count},(_,i)=>({src:i,dst:(i+1)%count,kind,moves}));
test('separate flyers and loose segments on one board do not share anything',()=>{
  assert.deepEqual([1,2,3,4].map(usualCycle),[6,8,10,12]);
  // 0 <-> 3 beside a ring 1 -> 2 -> 5 -> 6 -> 1, and a loose segment 4.
  const push=(src,dst,moves)=>({src,dst,kind:'push',moves});
  const flyers=flyersOf(7,[push(1,2,2),push(0,3,1),push(2,5,2),{...push(3,0,1),kind:'pull'},push(5,6,2),push(6,1,2)]);
  assert.deepEqual(flyers.map(({nodes,from,got,moves})=>[nodes,from,got,moves]),
    [[[0,3],[1,3],[1,1],1],[[1,2,5,6],[0,2,4,5],[2,2,2,2],2],[[4],[],[0],0]]);
  assert.deepEqual(flyers[1].arrows,ring(4,'push',2));
});
test('graphs survive being written and read, and bad text is refused',()=>{
  const graph={nodes:[{name:'A',x:0,y:0},{name:'B',x:120,y:-40.5}],cycle:13,
    arrows:[{src:'A',dst:'B',kind:'push',moves:3},{src:'B',dst:'A',kind:'pull',moves:.25}]};
  const text=write(graph);
  assert.equal(text,'{"segments":{"A":[0,0],"B":[120,-40.5]},"arrows":["A>B 3","B<A 0.25"],"cycle":13}');
  assert.deepEqual(read(text),{...graph,placed:true});
  const bare=read('{"arrows":["A>B 3","B>C 3"]}');
  assert.deepEqual([bare.nodes.map(node=>node.name),bare.cycle,bare.placed],[['A','B','C'],null,false]);
  for(const bad of ['hello','[]','3','{"arrows":["A>A 1"]}','{"arrows":["A>B"]}','{"arrows":["A>B 0"]}','{"segments":{"A b":[0,0]}}','{"arrows":[],"cycle":-1}'])
    assert.throws(()=>read(bad),undefined,bad);
});

test('suggestions keep every segment at its moves, lower the estimate, and say what they change',()=>{
  // Four segments, each pushed twice per cycle: a ring of pushes, a cross of pulls.
  const arrows=[{src:0,dst:1,kind:'push',moves:2},{src:1,dst:2,kind:'push',moves:1},{src:3,dst:2,kind:'pull',moves:1},
    {src:2,dst:3,kind:'push',moves:2},{src:3,dst:0,kind:'push',moves:1},{src:1,dst:0,kind:'pull',moves:1}];
  // As if a segment weighs what it brings and its partners: the real estimate is in Rust.
  const estimate=(count,arrows)=>{
    const loads=Array.from({length:count},(_,i)=>arrows.reduce((sum,{src,dst,kind,moves})=>sum+(src===i?moves:0)+(dst===i?kind==='pull'?1.5:1:0),0));
    return {pl:Math.max(...loads),loads,stretch:loads.map((_,i)=>arrows.flatMap(({dst},a)=>dst===i?[a]:[])),timing:{words:[]}};
  };
  const graph={count:4,arrows,moves:2,cycle:8},result=estimate(4,arrows),facts=factsOf(graph,result);
  const moves=({count,arrows})=>{const got=Array(count).fill(0);for(const {dst,moves} of arrows)got[dst]+=moves;return got;};
  for(const [name,suggester] of Object.entries(SUGGESTERS))for(const change of suggester(graph,result,facts)){
    assert.ok(moves(change).every(n=>n===2),name);
    assert.ok(change.arrows.every(arrow=>arrow.src!==arrow.dst&&arrow.moves>0),name);
  }
  assert.ok(randomChanges(graph,result,facts).every(change=>moves(change).every(n=>n===2)));
  const all=[...suggest(graph,{estimate})];
  assert.ok(all.length);
  for(const found of all){
    assert.ok(found.score.pl<Math.round(result.pl));
    assert.equal(typeof describe(found.did,i=>'ABCDE'[i]),'string');
  }
  assert.equal(describe([{move:[0,1,'push'],to:[2,'pull']}],i=>'ABC'[i]),'B: pulled by C, not pushed by A');
  assert.equal(describe([{move:[0,1,'push'],to:[0,'pull']}],i=>'ABC'[i]),'B: pulled, not pushed, by A');
  assert.equal(describe([{added:3},{move:[1,2,'push'],to:[3,'push']},{added:4},{move:[0,2,'pull'],to:[4,'pull']},{move:[0,1,'push'],to:[2,'push']}],i=>'ABCDE'[i]),
    'new segment D takes 1 move from B · new segment E takes 1 move from A · B: pushed by C, not pushed by A');
});
