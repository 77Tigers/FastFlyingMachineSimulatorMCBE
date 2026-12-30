import {readFileSync,readdirSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import test from 'node:test';
import assert from 'node:assert/strict';
import {identify,movesOf,applyMoves,shovedBy} from './blocks.js';
import {recorder,inCycle} from './cycle.js';
import {layout,distance,pureRing} from './view.js';
import {mainRing,bodiesOf} from './view.js';
import {flyersOf,usualCycle,withinMoves,evenMoves} from './estimate.js';
import {read,write} from './text.js';
import {rowsFinder} from './constructor.js';
import {suggest,SUGGESTERS,factsOf,randomChanges,describe} from './suggest.js';
import {serializeFlyer,packLink,unpackLink} from '../flyer-io.js';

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
  assert.equal(graph.heaviest,2);
  const names=graph.edges.map(({src,dst,kind,moves})=>[graph.nodes[src].material,graph.nodes[dst].material,kind,moves]);
  assert.deepEqual(names,[['slime','honey','push',1]]);
  assert.deepEqual(graph.nodes.map(node=>node.load),[0,2,1]);
});

test('the heaviest move counts too when only the start makes it',()=>{
  const at=(x,cells={},lists={})=>serializeFlyer(flyer({'0,0,0':SLIME,'1000,3,0':piston(),'0,5,5':piston(),[`${x},1,0`]:SLIME,...cells},lists)).bytes;
  const record=recorder(at(5));
  let x=5;
  for(let tick=0;tick<600;tick++){
    const move=tick%4===0;if(move)x++;
    const more=tick===0?{'20,1,0':(3|MOVING),'21,1,0':(3|MOVING)}:{};
    record.record(at(x,move?{'0,5,5':piston({state:1}),...more}:{},move?{'0,5,5':[`${x},1,0`,...Object.keys(more)]}:{}),[0,0,0]);
  }
  const graph=record.graph();
  assert.deepEqual([Math.max(...graph.nodes.map(node=>node.load)),graph.heaviest],[1,3]);
  assert.equal(graph.top.blocks.length,3);
  assert.equal(Math.max(...graph.pistonLoads.values()),3);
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
  assert.deepEqual(read(text),{...graph,moves:null,placed:true});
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
    return {pl:Math.max(...loads),burden:Math.max(...loads),loads,stretch:loads.map((_,i)=>arrows.flatMap(({dst},a)=>dst===i?[a]:[])),timing:{words:[]}};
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

test('a long tail is wound around the ring and nothing overlaps',()=>{
  const count=20,edges=[[0,1],[1,2],[2,3],[3,0],...Array.from({length:count-4},(_,i)=>[i+3,i+4])].map(([src,dst])=>({src,dst,kind:'push',moves:2}));
  const points=layout(Array.from({length:count},(_,i)=>({z:Math.cos(i),y:Math.sin(i)})),edges,'circle',1.4);
  for(const k of [0,1]){const values=points.map(point=>point[k]);assert.ok(Math.max(...values)-Math.min(...values)<8);}
  for(let a=0;a<count;a++)for(let b=0;b<a;b++)assert.ok(distance(points[a],points[b])>.8,`${a} and ${b}`);
});

test('no lines cross where that is possible, and the back stays on the left or at the bottom',()=>{
  // Three rings of eight inside each other.
  const at=(k,i)=>8*k+(i+8)%8,edges=[0,1,2].flatMap(k=>Array.from({length:8},(_,i)=>[[at(k,i),at(k,i+1)],...k<2?[[at(k,i),at(k+1,i)]]:[]]).flat()).map(([src,dst])=>({src,dst,kind:'push',moves:1}));
  const nodes=Array.from({length:24},(_,i)=>({x:3*Math.cos(i%8),y:i%5,z:i%3})),side=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  for(const how of ['circle','back','up']){
    const p=layout(nodes,edges,how);let crossings=0;
    edges.forEach(({src:a,dst:b},k)=>edges.slice(0,k).forEach(({src:c,dst:d})=>{
      if(new Set([a,b,c,d]).size===4&&side(p[a],p[b],p[c])*side(p[a],p[b],p[d])<0&&side(p[c],p[d],p[a])*side(p[c],p[d],p[b])<0)crossings++;}));
    assert.equal(crossings,0,how);
  }
  for(const [how,along] of [['back',([x])=>x],['up',([,y])=>-y]]){
    const at=layout([5,0,9,14].map(x=>({x,y:0,z:0})),[[0,1],[1,0],[0,2],[2,3]].map(([src,dst])=>({src,dst,kind:'push',moves:1})),how).map(along);
    assert.ok(at[1]<at[0]&&at[0]<at[2]&&at[2]<at[3],how);
    // Without a flyer: as drawn.
    const drawn=layout([{z:0,y:0},{z:3,y:3}],[{src:0,dst:1,kind:'push',moves:1}],how).map(along);
    assert.ok(drawn[0]<drawn[1],how);
  }
});

test('a pure ring is a circle from back to front too',()=>{
  const ring=Array.from({length:8},(_,i)=>({src:i,dst:(i+1)%8,kind:'push',moves:1})),nodes=ring.map((_,i)=>({x:i,y:i%3,z:i%2}));
  assert.ok(pureRing(8,ring));
  assert.ok(!pureRing(9,[...ring,{src:0,dst:8,kind:'push',moves:1}])&&!pureRing(8,[...ring,{src:0,dst:4,kind:'push',moves:1}]));
  for(const how of ['up','back']){
    const at=layout(nodes,ring,how),far=at.map(([x,y])=>Math.hypot(x,y));
    assert.ok(Math.max(...far)-Math.min(...far)<1e-6,how);
  }
});
test('as the camera sees it: what is to the right or above stays there',()=>{
  const spots=[[0,0],[4,.3],[8,0],[12,.2],[0,5],[4,5.2],[8,5]],pairs=[[0,1],[1,2],[2,3],[0,4],[4,5],[5,6]];
  const at=layout(spots.map(([z,y])=>({z,y})),pairs.map(([src,dst])=>({src,dst,kind:'push',moves:1})),'seen');
  spots.forEach(([z,y],i)=>spots.forEach(([w,v],j)=>{if(z-w>2)assert.ok(at[i][0]>at[j][0],`${i} right of ${j}`);if(y-v>2)assert.ok(at[i][1]<at[j][1],`${i} above ${j}`);}));
});

test('every file of the page can be read, and has no function twice',()=>{
  const files=['../app.js',...readdirSync(new URL('.',import.meta.url)).filter(name=>name.endsWith('.js'))];
  for(const name of files){
    const url=new URL(name,import.meta.url),check=spawnSync(process.execPath,['--check',fileURLToPath(url)],{encoding:'utf8'});
    assert.equal(check.status,0,check.stderr);
    const names=[...readFileSync(url,'utf8').matchAll(/^(?:export )?(?:async )?function (\w+)/gm)].map(found=>found[1]);
    assert.deepEqual(names.filter((one,i)=>names.indexOf(one)!==i),[],name); // the last one would take the place of the first
  }
});

test('a flyer fits in a link with its name and graph, and a damaged link says so',async()=>{
  const bytes=new Uint8Array(readFileSync(new URL('../../flyers/bank/pl11/nineteen_segments_3bps.flyer',import.meta.url))),notes={title:'Über – 3 bps',graph:{names:['A','B']}};
  const link=await packLink(bytes,notes);
  assert.match(link,/^[\w-]+$/);
  const back=await unpackLink(link);
  assert.deepEqual(back.notes,notes);assert.deepEqual(back.bytes,bytes);
  for(const bad of ['','9'+link.slice(1),link.slice(0,-20),link.slice(0,40)+'!'+link.slice(41),'1AAAA'])await assert.rejects(unpackLink(bad),/damaged/);
});

test('a dot is who may bring a piston: in the text, in a flyer, and in what a run shows',()=>{
  const text='{"segments":{"A":[0,0],"B":[1,0],"C":[2,0],"dot1":[1,1]},"arrows":["A-dot1","B-dot1","dot1>C 2","C>A 2","C>B 2"]}',graph=read(text);
  assert.equal(write(graph),text);
  for(const bad of ['["A-B","B>C 1"]','["A-dot1","dot1-dot2"]','["A-dot1","B>dot1 1"]','["A-dot1","B-dot1","dot1>A 1"]'])assert.throws(()=>read(`{"arrows":${bad}}`),undefined,bad);
  const at=name=>graph.nodes.findIndex(node=>node.name===name),[one,...more]=flyersOf(4,graph.arrows.map(arrow=>({...arrow,src:at(arrow.src),dst:at(arrow.dst)})));
  assert.deepEqual([more,one.nodes,one.dots,one.got,one.arrows[0]],[[],[0,1,2],[[0,1]],[2,2,2],{src:-1,dst:2,kind:'push',moves:2}]);
  // A suggestion can give its moves to others, and the dots stay.
  const all=randomChanges({count:3,...one},null,null);
  assert.ok(all.some(change=>change.arrows.some(({src,moves})=>src===-1&&moves===1)));
  assert.deepEqual(factsOf({count:3,...one},{loads:[1,1,1]}).partners.map(set=>[...set].sort()),[[2],[2],[0,1]]);

  // Every 4 ticks A and B move, and the piston that pushes C two ticks later came with one of them, by chance.
  const frame=(ab,c,cells={},lists={})=>serializeFlyer(flyer({'0,0,0':SLIME,'1000,3,0':piston(),'0,5,5':piston(),'0,6,5':piston(),
    [`${ab},1,0`]:SLIME,[`${ab},1,3`]:HONEY,[`${c},0,2`]:SLIME,[`${ab},0,2`]:piston(),...cells},lists)).bytes;
  let ab=5,c=9,random=1;
  const record=recorder(frame(ab,c));
  for(let tick=0;tick<600;tick++){
    let cells={},lists={};
    if(tick%4===0){
      random=random*48271%2147483647;ab++;
      const own=[[`${ab},1,0`],[`${ab},1,3`]];own[random%2].push(`${ab},0,2`);
      cells={'0,5,5':piston({state:1}),'0,6,5':piston({state:1}),[`${ab},0,2`]:piston()|MOVING};lists={'0,5,5':own[0],'0,6,5':own[1]};
    }
    if(tick%4===2){c++;cells={[`${ab},0,2`]:piston({state:1})};lists={[`${ab},0,2`]:[`${c},0,2`]};}
    record.record(frame(ab,c,cells,lists),[0,0,0]);
  }
  const {nodes,dots,edges,exact,sure,cycle}=record.graph();
  assert.deepEqual([dots.map(dot=>dot.map(i=>nodes[i].x)),edges.map(({src,dst,kind,moves,ticks})=>[src,nodes[dst].x,kind,moves,ticks]),exact,sure,cycle],[[[5,5]],[[-1,9,'push',1,[2]]],true,false,4]);
});

test('a flyer that repeats itself in half the cycle that it was drawn with is shown in the whole one',()=>{
  const run={cycle:4,cycles:100,exact:false,nodes:[{name:'A',moves:1,word:[1,0,0,0]},{name:'B',moves:1,word:[0,0,1,0]}],edges:[{src:0,dst:1,kind:'push',moves:.5,ticks:[2]}]};
  const got=inCycle(run,8);
  assert.deepEqual([got.cycle,got.cycles,got.nodes.map(({moves,word})=>[moves,word.join('')]),got.edges],[8,50,[[2,'10001000'],[2,'00100010']],[{src:0,dst:1,kind:'push',moves:1,ticks:[2,6]}]]);
  assert.deepEqual(inCycle(got,4).nodes,run.nodes); // and back
  assert.equal(inCycle(run,4),run);assert.equal(inCycle(run,6),run); // 6 is not a cycle of it
});

test('who shoves another body along gets the arrow, not the piston that fires',()=>{
  // The piston at 0 pushes the slime. That carries the piston at 3,1, which has the honey right in front of it; the slime at the end is pushed by the honey itself.
  const cells=flyer({'0,0,0':piston({state:1}),'2,0,0':SLIME|MOVING,'3,0,0':SLIME|MOVING,'3,1,0':piston()|MOVING,'4,1,0':HONEY|MOVING,'5,1,0':SLIME|MOVING},{'0,0,0':['2,0,0','3,0,0','3,1,0','4,1,0','5,1,0']});
  const {at,bodyOf,bodies}=identify(cells),[move]=movesOf(cells);applyMoves(at,[move],true);
  const x=b=>bodies[b].x,shoved=[...shovedBy(move,at,bodyOf)].map(([dst,[src,by]])=>[x(src),x(dst),bodyOf[by]<0]);
  assert.deepEqual(shoved,[[2.5,4,true],[4,5,false]]);
});

test('one piston that is brought by chance does not hide the cycle of the others',()=>{
  // A and B move together every 4 ticks. C is pushed 2 ticks later by two pistons in turn: the first one comes with A, the other with A or B.
  const frame=(ab,c,cells={},lists={})=>serializeFlyer(flyer({'0,0,0':SLIME,'1000,3,0':piston(),'0,5,5':piston(),'0,6,5':piston(),
    [`${ab},1,0`]:SLIME,[`${ab},1,3`]:HONEY,[`${c},0,2`]:SLIME,[`${ab},0,2`]:piston(),[`${ab},0,4`]:piston(),...cells},lists)).bytes;
  let ab=5,c=9,random=1;
  const record=recorder(frame(ab,c));
  for(let tick=0;tick<600;tick++){
    let cells={},lists={};
    if(tick%4===0){
      random=random*48271%2147483647;ab++;
      const own=[[`${ab},1,0`,`${ab},0,2`],[`${ab},1,3`]];own[random%2].push(`${ab},0,4`);
      cells={'0,5,5':piston({state:1}),'0,6,5':piston({state:1})};lists={'0,5,5':own[0],'0,6,5':own[1]};
    }
    if(tick%4===2){c++;const by=`${ab},0,${tick%8===2?2:4}`;cells={[by]:piston({state:1})};lists={[by]:[`${c},0,2`]};}
    record.record(frame(ab,c,cells,lists),[0,0,0]);
  }
  const {nodes,dots,edges,exact,sure,cycle}=record.graph();
  assert.deepEqual([cycle,exact,sure,dots.length,nodes.map(node=>node.moves),edges.map(({src,kind,moves,ticks})=>[src<0,kind,moves,ticks])],[8,true,false,1,[0,2,2,2],[[false,'push',1,[2]],[true,'push',1,[6]]]]);
});

test('says which arrows go with all moves in a row',()=>{
  // The constructor runs in tools/src/construct/rows.rs; here only what goes there and comes back.
  const sent=[],find=rowsFinder({call:(name,text)=>(sent.push(name,new TextDecoder().decode(text)),true),output:()=>new TextEncoder().encode('{"push":[[1],[]],"pull":[[],[]]}')});
  const got=find(2,[{src:0,dst:1,kind:'push',moves:3},{src:-1,dst:0,kind:'pull',moves:1}],4,12,{dots:[[0,1]]});
  assert.deepEqual(got.push,[[1],[]]);
  assert.deepEqual(sent,['gc_rows','graph 2 4 12 1\narrow 1 push 0 3\narrow 0 pull 2 1\ndot 0 1']);
  // Parts of moves go there as whole numbers, counted over more cycles.
  find(2,[{src:0,dst:1,kind:'push',moves:.5},{src:1,dst:0,kind:'pull',moves:.333333}],1,6);
  assert.equal(sent.at(-1),'graph 2 1 6 6\narrow 1 push 0 3\narrow 0 pull 1 2');
});

test('a move too many is wrong at its own segment and changes nothing for the others',()=>{
  const arrow=(src,dst,moves,kind='push')=>({src,dst,kind,moves}),arrows=[arrow(0,1,3),arrow(1,0,3),arrow(1,0,2,'pull')];
  assert.equal(flyersOf(2,arrows)[0].moves,5);
  const [one]=flyersOf(2,arrows,3);
  assert.deepEqual([one.moves,one.got,withinMoves(one).map(({moves})=>moves)],[3,[5,3],[3,1,2]]);
  assert.deepEqual(withinMoves(flyersOf(2,arrows,2)[0]).map(({moves})=>moves),[2,0,2]);
  assert.deepEqual([evenMoves(2,arrows),evenMoves(2,arrows.slice(0,2)),evenMoves(3,arrows.slice(0,2)),evenMoves(2,[])],[null,3,null,null]);
  const text='{"segments":{"A":[0,0],"B":[1,0]},"arrows":["A>B 3","B>A 4"],"moves":3,"cycle":12}';
  assert.equal(write(read(text)),text);
  assert.throws(()=>read('{"arrows":["A>B 1"],"moves":-1}'),/Bad moves/);
});

test('every block that a build may be without has an icon in the palette of the editor',()=>{
  // Without one the whole page stops, and these two files know the names only as text.
  const [panel,app]=['panel.js','../app.js'].map(file=>readFileSync(new URL(file,import.meta.url),'utf8'));
  const names=[...panel.match(/^const BLOCKS=.*$/m)[0].matchAll(/\['\w+','([^']+)',/g)].map(found=>found[1]);
  assert.ok(names.length>8);
  for(const name of names)assert.ok(app.includes(`label:'${name}'`),name);
});
