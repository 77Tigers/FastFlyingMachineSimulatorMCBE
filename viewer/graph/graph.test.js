import test from 'node:test';
import assert from 'node:assert/strict';
import {identify,movesOf,applyMoves} from './blocks.js';
import {recorder} from './cycle.js';
import {mainRing,bodiesOf} from './view.js';
import {estimate,flyersOf,usualCycle} from './estimate.js';
import {schedule,riders,counts} from './timing.js';
import {timingText} from './plan.js';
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
const pl=(count,arrows,moves,cycle=usualCycle(moves))=>{
  const {pl,timing}=estimate(count,arrows,moves,cycle);return timing.reason?`${timing.reason}${timing.complete?'':'?'}`:pl;
};
test('a ring of pushes works only with the right number of segments',()=>{
  assert.deepEqual([1,2,3,4].map(usualCycle),[6,8,10,12]);
  assert.deepEqual([2,3,4].map(n=>pl(n,ring(n,'push',2),2)),[9,'timing',9]);
  assert.deepEqual([3,4,5,6].map(n=>pl(n,ring(n,'push',3),3)),['timing','timing',14,'timing']);
  assert.deepEqual([3,4,6].map(n=>pl(n,ring(n,'push',4),4)),[17,'timing',17]);
});
test('a pair that pushes and pulls each other: possible at 1 move per cycle, not at 3',()=>{
  const pair=moves=>[{src:0,dst:1,kind:'push',moves},{src:1,dst:0,kind:'pull',moves}];
  assert.deepEqual([pl(2,pair(1),1),pl(2,pair(3),3)],[3,'timing']); // 3: bank/pl3
});
test('separate flyers and loose segments on one board do not share anything',()=>{
  // 0 <-> 3 beside a ring 1 -> 2 -> 5 -> 6 -> 1, and a loose segment 4.
  const push=(src,dst,moves)=>({src,dst,kind:'push',moves});
  const flyers=flyersOf(7,[push(1,2,2),push(0,3,1),push(2,5,2),{...push(3,0,1),kind:'pull'},push(5,6,2),push(6,1,2)]);
  assert.deepEqual(flyers.map(({nodes,from,got,moves})=>[nodes,from,got,moves]),
    [[[0,3],[1,3],[1,1],1],[[1,2,5,6],[0,2,4,5],[2,2,2,2],2],[[4],[],[0],0]]);
  assert.deepEqual(flyers[1].arrows,ring(4,'push',2));
});
test('the estimate depends on the shape of the graph only, and unfinished graphs have a timing',()=>{
  // The PL6 graph at 2.5 bps from tools/graph_search.py, numbered two ways.
  const arrows=[[3,1,'pull'],[0,1,'push'],[4,2,'pull'],[0,2,'push'],[2,3,'push'],[2,4,'push'],[1,3,'push'],[1,4,'push'],[2,0,'pull'],[1,0,'pull']]
    .map(([src,dst,kind])=>({src,dst,kind,moves:1}));
  const perm=[4,2,0,3,1],other=arrows.map(a=>({...a,src:perm[a.src],dst:perm[a.dst]})).reverse();
  const a=estimate(5,arrows,2,8),b=estimate(5,other,2,8);
  assert.equal(a.pl,6);assert.ok(a.timing.complete);
  assert.deepEqual(b.loads.toSorted(),a.loads.toSorted()); // segments that play the same part may swap
  const half=estimate(5,arrows.slice(0,7),2,8);
  assert.ok(half.timing.words);assert.ok(half.pl<=6);
});
test('every move of a schedule has its piston, and a piston rides for all its moves',()=>{
  const arrows=ring(5,'push',3),{words,picks,rounds}=schedule(5,arrows,3,10);
  assert.equal(rounds,1);assert.equal(picks.length,15);
  for(const {arrow,way,sources} of picks){
    assert.equal(words[arrows[arrow].dst][way.t],1);
    assert.equal(way.moves.length,3);assert.ok(sources.length);
  }
  assert.deepEqual(riders({words,picks,rounds},arrows).map(list=>Math.max(...list)),[3,3,3,3,3]);
});
test('a piston that touches two segments that move at once rides with both',()=>{
  const arrows=ring(3,'pull',4);
  assert.deepEqual(riders(schedule(3,arrows,4,12,{more:1}),arrows).map(list=>Math.max(...list)),[6,6,6]);
});

test('pistons that fire once in two cycles make one long cycle for the constructor',()=>{
  const arrows=ring(5,'push',1),{timing}=estimate(5,arrows,1,5),text=timingText(timing,arrows);
  assert.equal(timing.rounds,2);
  assert.match(text,/^arrow 1 push 0 2\n/);
  for(const [,word] of text.matchAll(/^word (\d+)$/gm)){assert.equal(word.length,10);assert.equal(word.slice(0,5),word.slice(5));}
});
test('a timing that cannot be built is left out for another one',()=>{
  const graph=[[2,0,'pull',3],[0,1,'push',1],[0,1,'pull',2],[1,2,'pull',2],[0,2,'push',1]].map(([src,dst,kind,moves])=>({src,dst,kind,moves}));
  const first=estimate(3,graph,3,14),next=estimate(3,graph,3,14,{avoid:[first.timing.words]});
  assert.notDeepEqual(next.timing.words,first.timing.words);
});

test('where two segments cannot do it alone, others carry a piston for a part of the cycle',()=>{
  const arrows=[[1,0,2],[0,1,1],[2,1,1],[0,2,2]].map(([src,dst,moves])=>({src,dst,kind:'push',moves})),{timing}=estimate(3,arrows,2,8);
  assert.equal(schedule(3,arrows,2,8,{more:1}).reason,'timing');
  const {arrow,way,by}=timing.picks.find(({by})=>by.length);
  for(const {z,ticks} of by)for(const t of ticks)assert.ok(timing.words[z][t]);
  assert.equal(way.byX.length+way.byY.length+by.flatMap(({ticks})=>ticks).length,2);
  assert.match(timingText(timing,arrows),new RegExp(`^move ${arrows[arrow].dst} ${way.t} push ${arrows[arrow].src}$`,'m'));
});

test('in a longer cycle a piston may stay out until the power beside it has left',()=>{
  const arrows=[[1,0,'push'],[0,1,'pull'],[0,2,'pull']].map(([src,dst,kind])=>({src,dst,kind,moves:1})),{timing}=estimate(3,arrows,1,7);
  assert.ok(schedule(3,arrows,1,7,{more:1}).reason);
  const {way,sources}=timing.picks.find(({way})=>way.hold),made=(z,t)=>counts(timing.words[z])[t+7];
  assert.equal(way.t,(way.e+2+way.hold)%7);
  // All that time its power stands still.
  for(const {z} of sources)assert.equal(made(z,way.e+2+way.hold-1),made(z,way.e));
  assert.match(timingText(timing,arrows),new RegExp(`^way \\S+ ${way.hold}$`,'m'));
});

test('where there are too many words to try them all, the search starts again in another order',()=>{
  // 40/13 bps with 14 segments, read from a flyer with PL19. The first pass alone stops at 23.
  const {nodes,arrows}=read('{"arrows":["C>A 4","C>B 2","C<B 1","E<B 1","A<C 1","I<C 1","J>C 2","E>D 3","F<D 1","B>E 3","D<E 1","D>F 4","I>G 4","E>H 4","H>I 4","H<J 1","I<J 1","L<J 1","M<J 1","M>K 4","J>L 3","M<L 1","L>M 4","G>N 4"]}');
  const at=name=>nodes.findIndex(node=>node.name===name),{pl,timing}=estimate(14,arrows.map(a=>({...a,src:at(a.src),dst:at(a.dst)})),4,13);
  assert.ok(pl<=20,`PL ${pl}`);assert.equal(timing.complete,false);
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
  const graph={count:4,arrows,moves:2,cycle:8},result=estimate(4,arrows,2,8),facts=factsOf(graph,result);
  const moves=({count,arrows})=>{const got=Array(count).fill(0);for(const {dst,moves} of arrows)got[dst]+=moves;return got;};
  for(const [name,suggester] of Object.entries(SUGGESTERS))for(const change of suggester(graph,result,facts)){
    assert.ok(moves(change).every(n=>n===2),name);
    assert.ok(change.arrows.every(arrow=>arrow.src!==arrow.dst&&arrow.moves>0),name);
  }
  assert.ok(randomChanges(graph,result,facts).every(change=>moves(change).every(n=>n===2)));
  for(const found of suggest(graph,{budget:30})){
    assert.ok(found.score.pl<Math.round(result.pl));
    assert.equal(typeof describe(found.did,i=>'ABCDE'[i]),'string');
  }
  assert.equal(describe([{move:[0,1,'push'],to:[2,'pull']}],i=>'ABC'[i]),'B: pulled by C, not pushed by A');
  assert.equal(describe([{move:[0,1,'push'],to:[0,'pull']}],i=>'ABC'[i]),'B: pulled, not pushed, by A');
  assert.equal(describe([{added:3},{move:[1,2,'push'],to:[3,'push']},{added:4},{move:[0,2,'pull'],to:[4,'pull']},{move:[0,1,'push'],to:[2,'push']}],i=>'ABCDE'[i]),
    'new segment D takes 1 move from B · new segment E takes 1 move from A · B: pushed by C, not pushed by A');
});
