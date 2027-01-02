// Follows every block of a flyer through the simulation. Blocks get a number at
// tick 0 and keep it; a "body" is one connected piece of slime or honey.

const directions=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
export const key=pos=>pos.join(',');
const coord=id=>id.split(',').map(Number);
const shifted=(pos,d,sign)=>[pos[0]+sign*d[0],pos[1]+sign*d[1],pos[2]+sign*d[2]];
/** The six places next to one. */
export const beside=id=>directions.map(d=>key(shifted(coord(id),d,1)));
const isGlue=kind=>kind===1||kind===2;
const PISTON=9,ARM=10;

// A, B, … Z, a, b, … z, then AA, AB, …
export function bodyName(i){
  const letters='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz';
  return i<52?letters[i]:letters[Math.floor((i-52)/26)%26]+letters[(i-52)%26];
}

/** Number the blocks of a parsed flyer (piston arms excluded) in file order and find
 * the bodies, named back to front as in tools/carry_graph.py. */
export function identify({cells},origin=[0,0,0]){
  const blocks=[...cells].filter(([,cell])=>(cell&15)!==ARM).map(([id,cell])=>[shifted(coord(id),origin,1),cell&15]);
  const at=new Map(blocks.map(([pos],i)=>[key(pos),i]));
  const found=[],seen=new Set();
  blocks.forEach(([,kind],start)=>{
    if(!isGlue(kind)||seen.has(start))return;
    const members=[start];seen.add(start);
    for(const i of members)for(const d of directions){
      const next=at.get(key(shifted(blocks[i][0],d,1)));
      if(next!==undefined&&!seen.has(next)&&blocks[next][1]===kind){seen.add(next);members.push(next);}
    }
    const mean=axis=>members.reduce((sum,i)=>sum+blocks[i][0][axis],0)/members.length;
    const along=members.map(i=>blocks[i][0][0]);
    found.push({material:kind===1?'slime':'honey',members,x:mean(0),y:mean(1),z:mean(2),length:1+along.reduce((a,b)=>Math.max(a,b))-along.reduce((a,b)=>Math.min(a,b))});
  });
  found.sort((a,b)=>a.x-b.x);
  const bodyOf=new Array(blocks.length).fill(-1);
  found.forEach((body,b)=>{body.name=bodyName(b);for(const i of body.members)bodyOf[i]=b;});
  return {at,bodyOf,bodies:found};
}

/** Every push and pull that started in the tick that produced `flyer`. Such a piston
 * is in state 1 (extending) or 3 (retracting) and lists the blocks it moved. */
export function movesOf(flyer,origin=[0,0,0]){
  const moves=[];
  for(const [owner,members] of flyer.pistonLists){
    const cell=flyer.cells.get(owner);
    if(cell===undefined||(cell&15)!==PISTON)continue;
    const state=(cell>>10)&3;
    if(state!==1&&state!==3)continue;
    const back=state===1?-1:1,d=directions[(cell>>5)&7];
    const to=members.map(id=>shifted(coord(id),origin,1));
    moves.push({piston:key(shifted(coord(owner),origin,1)),pull:state===3,
      from:to.map(pos=>key(shifted(pos,d,back))),to:to.map(key)});
  }
  return moves;
}

/** Apply a tick's moves to a Map position -> block number (or undo them). */
export function applyMoves(at,moves,undo=false){
  const placed=[];
  for(const {from,to} of moves){
    const a=undo?to:from,b=undo?from:to;
    for(let i=0;i<a.length;i++){const id=at.get(a[i]);if(id!==undefined)placed.push([b[i],id]);}
    for(const pos of a)at.delete(pos);
  }
  for(const [pos,id] of placed)at.set(pos,id);
}

/** One stroke can move several bodies: the one that the piston reaches, and those that this shoves along, with a block of its own or with one that hangs on
 * it (mostly a piston that is in). body -> [the body that shoves it, that block]. `at`: where all blocks are before the move. */
export function shovedBy({piston,pull,from,to},at,bodyOf){
  const d=shifted(coord(to[0]),coord(from[0]),-1),own=new Set(from);
  const body=pos=>own.has(pos)?bodyOf[at.get(pos)]??-1:-1,ahead=(pos,n)=>key(shifted(coord(pos),d,n)),shoved=new Map();
  let first=ahead(piston,pull?-2:1); // the block that it touches
  while(own.has(first)&&body(first)<0)first=ahead(first,1);
  if(!own.has(first))return shoved;
  const moved=[body(first)],fronts=from.filter(pos=>body(pos)>=0&&own.has(ahead(pos,-1))&&body(ahead(pos,-1))!==body(pos));
  for(const src of moved)for(const pos of fronts){
    const dst=body(pos);if(moved.includes(dst))continue;
    // Straight back from the body: blocks without glue, until one that hangs on the other body, or that body itself.
    for(let behind=ahead(pos,-1);own.has(behind);behind=ahead(behind,-1)){
      const hangs=body(behind)<0&&beside(behind).some(pos=>body(pos)===src);
      if(hangs||body(behind)===src){shoved.set(dst,[src,at.get(behind)]);moved.push(dst);break;}
      if(body(behind)>=0)break;
    }
  }
  return shoved;
}
