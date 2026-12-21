// What a carry graph looks like: where its segments go, and the lines between them.
export const el=(tag,attributes={},parent)=>{
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const name in attributes)node.setAttribute(name,attributes[name]);
  parent?.append(node);return node;
};
export const rounded=value=>String(Math.round(value*10)/10);
export const distance=(a,b)=>Math.hypot(b[0]-a[0],b[1]-a[1])||1e-6;

/** The longest loop of arrows (the one with most moves among equals), as node numbers
 * in order. Gives up looking for a longer one after a fixed number of steps. */
export function mainRing(count,edges){
  const out=Array.from({length:count},()=>new Map());
  for(const {src,dst,moves} of edges)if(src!==dst)out[src].set(dst,Math.max(moves,out[src].get(dst)||0));
  const next=out.map(map=>[...map].sort((a,b)=>b[1]-a[1]));
  let best=[],bestMoves=0,steps=0;
  for(let start=0;start<count;start++){
    const path=[start],on=new Set(path);
    (function walk(node,total){
      for(const [to,moves] of next[node]){
        if(++steps>200000)return;
        if(to===start){
          if(path.length>best.length||(path.length===best.length&&total+moves>bestMoves)){best=[...path];bestMoves=total+moves;}
        }else if(to>start&&!on.has(to)){ // loops through earlier starts are already known
          on.add(to);path.push(to);walk(to,total+moves);path.pop();on.delete(to);
        }
      }
    })(start,0);
  }
  return best;
}

/** Places the main ring on a circle, turned to match the true positions `home` as well
 * as possible, and the other nodes outward from the ring node they hang on. Neighbours
 * on the ring are 1 apart. Returns {points, fixed}, or null without a ring. */
function onCircle(home,edges){
  const ring=mainRing(home.length,edges),n=ring.length;if(n<2)return null;
  const angle=i=>Math.atan2(home[i][1],home[i][0]),radius=.5/Math.sin(Math.PI/n),turn=2*Math.PI/n;
  let best=null;
  for(const way of [1,-1]){
    const off=ring.map((i,k)=>angle(i)-way*turn*k),sum=f=>off.reduce((total,a)=>total+f(a),0);
    const start=Math.atan2(sum(Math.sin),sum(Math.cos)),miss=-sum(a=>Math.cos(a-start));
    if(!best||miss<best.miss-1e-9)best={way,start,miss};
  }
  const at=new Map(ring.map((i,k)=>[i,best.start+best.way*turn*k])),points=home.map(([x,y])=>[x*(radius+2),y*(radius+2)]);
  const place=(i,r)=>{points[i]=[r*Math.cos(at.get(i)),r*Math.sin(at.get(i))];};
  for(const i of ring)place(i,radius);
  const near=home.map(()=>new Map());
  for(const {src,dst,moves} of edges)for(const [a,b] of [[src,dst],[dst,src]])near[a].set(b,(near[a].get(b)||0)+moves);
  for(let front=new Set(ring),r=radius+1;front.size;r++){
    const hung=new Map();
    for(let i=0;i<home.length;i++)if(!at.has(i)){
      const parent=[...near[i]].filter(([j])=>front.has(j)).sort((a,b)=>b[1]-a[1])[0]?.[0];
      if(parent!==undefined)hung.set(parent,[...(hung.get(parent)||[]),i]);
    }
    const added=new Set();
    for(const [parent,kids] of hung){
      kids.sort((a,b)=>angle(a)-angle(b));
      kids.forEach((i,k)=>{at.set(i,at.get(parent)+(k-(kids.length-1)/2)/r);place(i,r);added.add(i);});
    }
    front=added;
  }
  return {points,fixed:new Set(ring)};
}

const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const crosses=(a,b,c,d)=>cross(a,b,c)*cross(a,b,d)<0&&cross(c,d,a)*cross(c,d,b)<0;
/** How far c is from the line between a and b. */
function off(a,b,c){
  const dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((c[0]-a[0])*dx+(c[1]-a[1])*dy)/(dx*dx+dy*dy||1e-6)));
  return distance([a[0]+t*dx,a[1]+t*dy],c);
}
/** The main ring on a circle, and all that hangs on it wound around it, one by one where it stays closest to the middle: long tails do not stick
 * out. `wide`: width of the board over its height. */
function wound({points,fixed},edges,wide){
  const count=points.length,at=points.map((point,i)=>fixed.has(i)?point:null),near=points.map(()=>new Map());
  for(const {src,dst,moves} of edges)if(src!==dst)for(const [a,b] of [[src,dst],[dst,src]])near[a].set(b,(near[a].get(b)||0)+moves);
  const lines=[],placed=[...fixed],radius=distance(points[placed[0]],[0,0]),[sx,sy]=[Math.sqrt(wide),1/Math.sqrt(wide)];
  const join=i=>{for(const j of near[i].keys())if(at[j]&&j!==i&&!lines.some(([a,b])=>(a===i&&b===j)||(a===j&&b===i)))lines.push([i,j]);};
  placed.forEach(join);
  // How much hangs on it: the longest tail goes first, next to the ring.
  const depth=(i,seen)=>1+Math.max(0,...[...near[i].keys()].filter(j=>!at[j]&&!seen.has(j)).map(j=>depth(j,new Set([...seen,j]))));
  const from=new Map();
  for(;;){
    const last=placed.at(-1),open=[];
    for(const p of placed)for(const [i,moves] of near[p])if(!at[i])open.push({i,p,moves,on:p===last&&!fixed.has(p)});
    if(!open.length)break;
    // Go on with the tail that was begun, else begin the longest one.
    const {i,p}=(open.some(one=>one.on)?open.filter(one=>one.on):open).map(one=>({...one,deep:count>40?0:depth(one.i,new Set([one.i]))})).sort((a,b)=>b.deep-a.deep||b.moves-a.moves)[0];
    const back=from.get(p),old=back===undefined?null:Math.atan2(at[p][1]-at[back][1],at[p][0]-at[back][0]);let best=null;
    for(const r of [1,1.25])for(let k=0;k<48;k++){
      const angle=k*Math.PI/24,to=[at[p][0]+r*Math.cos(angle),at[p][1]+r*Math.sin(angle)];
      let cost=Math.hypot(to[0]/sx,to[1]/sy)+2*(r-1)+6*Math.max(0,radius+.6-Math.hypot(...to)); // inside the ring are its own arrows
      if(old!==null)cost+=.25*(1-Math.cos(angle-old));
      for(const j of placed)cost+=6*Math.max(0,.98-distance(at[j],to));
      if(best&&cost>=best.cost)continue; // it only gets worse
      for(const j of near[i].keys())if(at[j]){
        if(j!==p)cost+=.6*Math.max(0,distance(at[j],to)-1);
        for(const [a,b] of lines){
          if(a!==j&&b!==j&&crosses(at[a],at[b],at[j],to))cost+=3;
        }
        for(const other of placed)if(other!==j)cost+=6*Math.max(0,.5-off(at[j],to,at[other]));
      }
      if(best&&cost>=best.cost)continue;
      for(const [a,b] of lines)cost+=6*Math.max(0,.6-off(at[a],at[b],to))*(a===p||b===p?.5:1);
      if(!best||cost<best.cost-1e-9)best={cost,to};
    }
    at[i]=best.to;from.set(i,p);placed.push(i);join(i);
  }
  return at.map((point,i)=>point??points[i]);
}

/** Drawings that have no lines that cross if the graph is well connected (Tutte): one loop on a circle, everything else in the middle of its neighbours.
 * The best few by how many lines cross, `wide` as in layout. */
function stretched(n,pairs,wide){
  const near=Array.from({length:n},()=>new Set());for(const [a,b] of pairs){near[a].add(b);near[b].add(a);}
  // What hangs on one line only comes later.
  const core=near.map(set=>new Set(set)),hung=[];
  for(let more=true;more;){more=false;core.forEach((set,i)=>{if(set.size===1){const [p]=set;hung.push([i,p]);set.clear();core[p].delete(i);more=true;}});}
  const inside=core.flatMap((set,i)=>set.size?[i]:[]);if(inside.length<3)return [];
  const loops=new Map();
  for(const [u,v] of pairs)if(core[u].has(v))for(const w of [null,...core[u]]){
    // The shortest way back, also for each way to start.
    if(w===v)continue;
    const from=new Map([[u,null]]),queue=[];if(w===null)queue.push(u);else{from.set(w,u);queue.push(w);}
    while(queue.length&&!from.has(v)){const a=queue.shift();for(const b of core[a])if(!from.has(b)&&!(a===u&&b===v)){from.set(b,a);queue.push(b);}}
    if(!from.has(v))continue;
    const loop=[];for(let a=v;a!==null;a=from.get(a))loop.push(a);
    const on=new Set(loop);if(loop.some(a=>[...core[a]].filter(b=>on.has(b)).length!==2))continue;
    // It is the edge of the drawing only if the rest stays in one piece.
    const rest=inside.filter(i=>!on.has(i)),seen=new Set(rest.slice(0,1)),walk=[...seen];
    while(walk.length)for(const b of core[walk.pop()])if(!on.has(b)&&!seen.has(b)){seen.add(b);walk.push(b);}
    loops.set([...loop].sort((a,b)=>a-b).join(),{loop,torn:seen.size<rest.length});
  }
  const best=[...loops.values()].sort((a,b)=>a.torn-b.torn||b.loop.length-a.loop.length).slice(0,8).map(({loop})=>{
    const at=Array.from({length:n},(_,i)=>[1e-3*Math.cos(i),1e-3*Math.sin(i)]),fixed=new Set(loop),r=.6*Math.sqrt(n)+.3;
    loop.forEach((i,k)=>{const angle=2*Math.PI*k/loop.length;at[i]=[r*Math.cos(angle)*Math.sqrt(wide),r*Math.sin(angle)/Math.sqrt(wide)];});
    for(let round=0;round<300;round++)for(const i of inside)if(!fixed.has(i)){
      const list=[...core[i]];at[i]=[0,1].map(k=>list.reduce((sum,j)=>sum+at[j][k],0)/list.length);
    }
    for(const [i,p] of hung.toReversed()){const far=distance(at[p],[0,0]),k=1+.6/Math.max(.3,far);at[i]=[at[p][0]*k+.05*Math.cos(i),at[p][1]*k+.05*Math.sin(i)];}
    return {at,crossings:crossingsOf(at,pairs)};
  });
  return best.sort((a,b)=>a.crossings-b.crossings).slice(0,2).map(({at})=>at);
}
function crossingsOf(at,pairs){
  let sum=0;
  for(let k=0;k<pairs.length;k++)for(let l=0;l<k;l++){const [a,b]=pairs[k],[c,d]=pairs[l];if(a!==c&&a!==d&&b!==c&&b!==d&&crosses(at[a],at[b],at[c],at[d]))sum++;}
  return sum;
}
/** The drawing with the fewest lines that cross, from `first` or else from others. */
function clear(first,pairs,wide,along=null,down=null){
  // A large graph that would be a tangle starts from there at once.
  const starts=()=>stretched(first.length,pairs,wide),early=first.length>30?starts().filter(at=>!crossingsOf(at,pairs)):[];
  let best=early.length?{crossings:Infinity}:untangle(first,pairs,wide,along,down);
  for(const strict of !along?[1]:first.length>30?[.25,.03,1]:[1,.25,.03])if(best.crossings)for(const start of early.length?early.map(at=>at.map(p=>[...p])):starts()){
    if(along){ // turned to match
      const turns=Array.from({length:24},(_,k)=>[1,-1].map(side=>start.map(([x,y])=>{const a=k*Math.PI/12;return [x*Math.cos(a)-side*y*Math.sin(a),x*Math.sin(a)+side*y*Math.cos(a)];}))).flat();
      const mean=list=>list.reduce((a,b)=>a+b)/list.length,x0=mean(along),y0=down&&mean(down),fits=at=>at.reduce((sum,[x,y],i)=>sum+x*(along[i]-x0)+(down?y*(down[i]-y0):0),0);
      start.splice(0,start.length,...turns.sort((a,b)=>fits(b)-fits(a))[0]);
    }
    const next=untangle(start,pairs,wide,along,down,.12,strict);
    if(next.crossings<best.crossings)best=next;
    if(!best.crossings)break;
  }
  return best.points;
}
/** Moves nodes until no lines cross and nothing is in the way, if it can: always the same for the same graph. `pairs`: which nodes have a line. `along`: where
 * nodes are from left to right if that matters, in blocks: those that are clearly behind another one stay left of it; `down`: the same from
 * top to bottom. Without them they stay near where they
 * were. `hot`: how much worse it may get on the way, `strict`: how much the order matters. Returns {points, crossings}. */
function untangle(from,pairs,wide,along=null,down=null,hot=.8,strict=1){
  const n=from.length,m=pairs.length,X=Float64Array.from(from,p=>p[0]),Y=Float64Array.from(from,p=>p[1]),A=Int32Array.from(pairs,p=>p[0]),B=Int32Array.from(pairs,p=>p[1]);
  const lines=from.map(()=>[]),wx=1/(wide*.3*n),wy=wide/(.3*n),order=.8*strict*Math.min(1,10/n);
  pairs.forEach(([a,b],k)=>{lines[a].push(k);lines[b].push(k);});
  const Fx=Float64Array.from(X),Fy=Float64Array.from(Y),L=Float64Array.from(along??[]),D=Float64Array.from(down??[]),hasL=!!along,hasD=!!down;
  let seed=1;const random=()=>{seed=(seed*48271)%2147483647;return seed/2147483647;};
  /** How much closer than .5 the point is to the line from a to b. */
  const close=(ax,ay,bx,by,x,y)=>{
    const dx=bx-ax,dy=by-ay;let t=((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy||1e-6);t=t<0?0:t>1?1:t;
    const ex=ax+t*dx-x,ey=ay+t*dy-y,d=ex*ex+ey*ey;return d>=.25?0:.5-Math.sqrt(d);
  };
  const wrong=(ahead,is)=>{const far=ahead<0?-ahead:ahead;if(far<1)return 0;const miss=(far>2.5?.5:.2*far)-(ahead>0?is:-is);return miss>0?order*miss:0;};
  /** What is wrong with node i where it is, and with its lines; anything above `most` if it is more than that. The cheapest comes first. */
  const cost=(i,most)=>{
    const x=X[i],y=Y[i],own=lines[i];
    let sum=0;
    if(hasL)sum=.05*(x*x*wx+y*y*wy);else{const dx=x-Fx[i],dy=y-Fy[i];sum=.03*Math.sqrt(dx*dx+dy*dy);}
    for(let q=0;q<own.length;q++){
      const k=own[q],j=A[k]===i?B[k]:A[k],dx=X[j]-x,dy=Y[j]-y,d=dx*dx+dy*dy;
      if(d>1.21)sum+=.35*(Math.sqrt(d)-1.1);
    }
    for(let j=0;j<n;j++){
      if(j===i)continue;
      const dx=x-X[j],dy=y-Y[j],d=dx*dx+dy*dy;
      if(d<1.1025)sum+=5*(1.05-Math.sqrt(d));
      if(hasL)sum+=wrong(L[i]-L[j],dx);
      if(hasD)sum+=wrong(D[i]-D[j],dy);
    }
    if(sum>most)return sum;
    for(let k=0;k<m;k++){
      const a=A[k],b=B[k];if(a===i||b===i)continue;
      const ax=X[a]-x,ay=Y[a]-y,bx=X[b]-x,by=Y[b]-y;
      if((ax>.5&&bx>.5)||(ax<-.5&&bx<-.5)||(ay>.5&&by>.5)||(ay<-.5&&by<-.5))continue;
      sum+=6*close(ax,ay,bx,by,0,0);
    }
    for(let q=0;q<own.length;q++){
      if(sum>most)return sum;
      const k=own[q],j=A[k]===i?B[k]:A[k],qx=X[j],qy=Y[j],dx=qx-x,dy=qy-y,left=x<qx?x:qx,right=x<qx?qx:x,top=y<qy?y:qy,low=y<qy?qy:y;
      for(let l=0;l<m;l++){
        const a=A[l],b=B[l],ax=X[a],bx=X[b];
        if((ax<left&&bx<left)||(ax>right&&bx>right))continue;
        const ay=Y[a],by=Y[b];
        if((ay<top&&by<top)||(ay>low&&by>low)||a===i||b===i||a===j||b===j)continue;
        if((dx*(ay-y)-dy*(ax-x))*(dx*(by-y)-dy*(bx-x))<0&&((bx-ax)*(y-ay)-(by-ay)*(x-ax))*((bx-ax)*(qy-ay)-(by-ay)*(qx-ax))<0)sum+=2.5;
      }
      for(let o=0;o<n;o++){
        const ox=X[o],oy=Y[o];
        if(ox<left-.5||ox>right+.5||oy<top-.5||oy>low+.5||o===i||o===j)continue;
        sum+=6*close(x,y,qx,qy,ox,oy);
      }
    }
    return sum;
  };
  const steps=Math.min((hot>.5?900:500)*n,Math.round(1.6e7/((m+n)*(1+2*m/n))));
  for(let step=0;step<steps;step++){
    const left=1-step/steps,heat=hot*left*left+.002,i=Math.floor(random()*n),x=X[i],y=Y[i],kind=random();
    const most=-heat*Math.log(random()); // how much worse this step may be
    if(kind<.08&&n>2){ // change places with another one
      const j=Math.floor(random()*n);if(j===i)continue;
      const was=cost(i,Infinity)+cost(j,Infinity),u=X[j],v=Y[j];
      X[i]=u;Y[i]=v;X[j]=x;Y[j]=y;
      const one=cost(i,was+most);
      if(one>was+most||one+cost(j,was+most-one)>was+most){X[i]=x;Y[i]=y;X[j]=u;Y[j]=v;}
      continue;
    }
    const was=cost(i,Infinity)+most,angle=2*Math.PI*random();let r=(.05+(hot>.5?1.2:.5)*left)*random(),to=i;
    if(kind<.3&&lines[i].length){const k=lines[i][Math.floor(random()*lines[i].length)];to=A[k]===i?B[k]:A[k];r=1.05+.5*random();} // beside one that it has a line with
    X[i]=X[to]+r*Math.cos(angle);Y[i]=Y[to]+r*Math.sin(angle);
    if(cost(i,was)>was){X[i]=x;Y[i]=y;}
  }
  const points=from.map((_,i)=>[X[i],Y[i]]);
  return {points,crossings:crossingsOf(points,pairs)};
}

/** Whether the graph is one ring and nothing else. */
export function pureRing(count,edges){
  const near=Array.from({length:count},()=>new Set());
  for(const {src,dst} of edges)if(src!==dst){near[src].add(dst);near[dst].add(src);}
  return count>2&&near.every(set=>set.size===2)&&mainRing(count,edges).length===count;
}
/** Even out arrow lengths and keep nodes off each other and arrows from crossing, while staying close to the true positions or to the circle.
 * `how`: 'circle' (the main ring on a circle), 'back' (the back of the flyer on the left, its front on the right, about), 'up' (the same from the bottom to the top), or 'seen'
 * (as the nodes are: z to the right, y up). A pure ring is a circle from back to front too. Returns points with arrow length ~1. */
export function layout(nodes,edges,how='circle',wide=1){
  // As from left to right, on a board turned a quarter.
  if(how==='up')return layout(nodes.map(node=>node.x===undefined?{z:node.y,y:-node.z}:node),edges,'back',1/wide).map(([along,across])=>[across,-along]);
  const count=nodes.length,seen=nodes.map(({x,y,z})=>how==='back'&&x!==undefined?[x,z-y]:[z,-y]),mean=k=>seen.reduce((sum,point)=>sum+point[k],0)/count;
  const middle=[mean(0),mean(1)],extent=Math.max(1e-6,...seen.map(point=>Math.max(...[0,1].map(k=>Math.abs(point[k]-middle[k])))));
  // Bodies behind each other start a hair apart, in order, so they can separate.
  const home=seen.map((point,i)=>[(point[0]-middle[0])/extent+i*1e-3,(point[1]-middle[1])/extent]);
  const pairs=[...new Set(edges.map(({src,dst})=>src<dst?`${src},${dst}`:`${dst},${src}`))].map(pair=>pair.split(',').map(Number));
  const ring=(how==='circle'||how==='back'&&pureRing(count,edges))&&onCircle(home,edges);
  if(ring){
    const neat=wound(ring,edges,wide);
    return tangled(neat,pairs)?clear(neat,pairs,wide):neat;
  }
  if(how==='back'){
    const along=nodes.map(({x,z})=>x??z),low=Math.min(...along),far=Math.max(1,Math.max(...along)-low),long=1.1*Math.sqrt(count*wide);
    return clear(home.map(([,v],i)=>[((along[i]-low)/far-.5)*long,v*long/wide/2]),pairs,wide,nodes[0].x===undefined?along.map(x=>(x-low)*20/far):along);
  }
  // Near where they are seen, in both directions.
  return clear(home.map(([x,y])=>[x*.55*Math.sqrt(count),y*.55*Math.sqrt(count)]),pairs,wide,home.map(([x])=>10*x),home.map(([,y])=>10*y));
}
/** Do lines cross, or go through a node? */
const tangled=(at,pairs)=>pairs.some(([a,b],k)=>pairs.slice(0,k).some(([c,d])=>a!==c&&a!==d&&b!==c&&b!==d&&crosses(at[a],at[b],at[c],at[d]))
  ||at.some((point,i)=>i!==a&&i!==b&&off(at[a],at[b],point)<.3));

export const R=19; // of a node
/** Where a new segment goes that was put at `point` with arrows of `kind` from the nodes at `sources`: in front of them if pushed, behind them if
 * pulled, as in most flyers, and off the `others`. `how`: as in layout; only from back to front has a front. `gap`: the least between nodes. */
export function placeFor(point,sources,kind,others,how,gap){
  const front={up:[0,-1],back:[1,0]}[how];if(!front||!sources.length)return point;
  const way=front.map(v=>kind==='push'?v:-v),ahead=Math.min(...sources.map(p=>(point[0]-p[0])*way[0]+(point[1]-p[1])*way[1])),on=Math.max(0,gap-ahead);
  if(!on)return point;
  const [x,y]=[point[0]+way[0]*on,point[1]+way[1]*on];
  for(let k=0;;k++){ // to the sides until there is room
    const aside=Math.ceil(k/2)*(k%2?1:-1)*gap/2,at=[x+way[1]*aside,y+way[0]*aside];
    if(others.every(p=>distance(p,at)>=.8*gap))return at;
  }
}
/** What a segment sets going: for every tick {tick, arrows, nodes}, the arrows that fire then and the nodes that move. Starts when `start` moves
 * after its longest rest. What a segment does counts for one cycle from when the wave gets there, so the wave passes. `arrows`: {src,dst,ticks}. */
export function waveFrom(start,arrows,cycle){
  const of=end=>[...new Set(arrows.filter(arrow=>arrow[end]===start).flatMap(({ticks})=>ticks))],own=of('dst'),begins=own.length?own:of('src');
  if(!begins.length)return [];
  const rest=t=>Math.min(...begins.map(other=>(t-other+cycle-1)%cycle+1)),first=begins.reduce((a,b)=>rest(b)>rest(a)?b:a);
  const reached=new Map([[start,0]]),steps=[];let last=[],end=cycle;
  for(let k=0;k<end;k++){
    const tick=(first+k)%cycle,lit=arrows.filter(({src,ticks})=>k<reached.get(src)+cycle&&ticks.includes(tick)),moved=lit.map(({dst})=>dst);
    if(k<cycle&&own.includes(tick))moved.push(start);
    steps.push({tick,arrows:new Set(lit),nodes:new Set([...last,...moved])}); // a move takes two ticks
    for(const node of moved)if(!reached.has(node)){reached.set(node,k+1);end=k+1+cycle;}
    last=moved;
  }
  while(steps.length&&!steps.at(-1).nodes.size)steps.pop();
  return steps;
}
/** The line of an arrow between nodes at a and b: straight if it is the only one between them (`alone`), else curved. Opposite arrows bend
 * away from each other; `nth` arrows before it already run the same way. Returns the path and its point at 0..1. */
export function curve(a,b,nth=0,alone=false){
  const length=distance(a,b),bend=alone?0:Math.min(.125*length,30)*(nth?2.3:1);
  const c=[(a[0]+b[0])/2-(b[1]-a[1])/length*bend,(a[1]+b[1])/2+(b[0]-a[0])/length*bend];
  // An arrow from below ends before the bar of the segment, which is there.
  const bar=(p,gap)=>{const x=Math.abs(c[0]-p[0]),y=c[1]-p[1],d=distance(p,c);return y>0&&x*(R+11)<y*(R+2)?Math.max(gap,(R+11)*d/y):gap;};
  const toward=(p,gap)=>{const d=distance(p,c);return [p[0]+(c[0]-p[0])/d*gap,p[1]+(c[1]-p[1])/d*gap];};
  const start=toward(a,bar(a,R+1)),end=toward(b,bar(b,R+3));
  return {d:`M${start} Q${c} ${end}`,at:t=>[0,1].map(i=>(1-t)**2*start[i]+2*t*(1-t)*c[i]+t*t*end[i])};
}
export const strokeWidth=moves=>.8+1.2*Math.sqrt(moves);
/** Arrow heads, for marker-end="url(#arrow-push)" and "url(#arrow-pull)". */
export function arrowHeads(svg){
  const defs=el('defs',{},svg);
  for(const kind of ['push','pull'])el('path',{d:'M0,1 L9,5 L0,9 z',class:`head ${kind}`},
    el('marker',{id:`arrow-${kind}`,viewBox:'0 0 10 10',refX:8.5,refY:5,markerWidth:11,markerHeight:11,orient:'auto',markerUnits:'userSpaceOnUse'},defs));
}

/** The bodies drawn purple, in the graph and in the flyer: a body itself, or both ends of an arrow. */
export const bodiesOf=item=>!item?[]:item.arrow?[item.arrow.src,item.arrow.dst]:[item.body];
