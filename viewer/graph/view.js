// Draws a carry graph as SVG, bodies near their (z, y) position in the flyer.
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

/** Even out arrow lengths and keep nodes off each other and off other arrows, while
 * staying close to the true positions, or to the circle. Returns points with arrow length ~1. */
export function layout(nodes,edges,circle){
  const count=nodes.length,mean=axis=>nodes.reduce((sum,node)=>sum+node[axis],0)/count;
  const cz=mean('z'),cy=mean('y');
  const extent=Math.max(1e-6,...nodes.map(node=>Math.max(Math.abs(node.z-cz),Math.abs(node.y-cy))));
  // Bodies stacked along x start a hair apart, in x order, so they can separate.
  let home=nodes.map((node,i)=>[(node.z-cz)/extent+i*1e-3,(cy-node.y)/extent]);
  const pairs=[...new Set(edges.map(({src,dst})=>src<dst?`${src},${dst}`:`${dst},${src}`))].map(pair=>pair.split(',').map(Number));
  const lengths=pairs.map(([a,b])=>distance(home[a],home[b])).sort((a,b)=>a-b);
  let unit=Math.max(Math.min(.75,2.4/Math.sqrt(count)),lengths[lengths.length>>1]||0),fixed=new Set();
  const ring=circle&&onCircle(home,edges);
  if(ring){home=ring.points;fixed=ring.fixed;unit=1;}
  const points=home.map(point=>[...point]),steps=600;
  for(let step=0;step<steps;step++){
    const force=points.map(()=>[0,0]);
    const push=(i,dx,dy,f)=>{force[i][0]+=dx*f;force[i][1]+=dy*f;};
    for(const [a,b] of pairs){
      const d=distance(points[a],points[b]),f=(d-unit)/d,dx=points[b][0]-points[a][0],dy=points[b][1]-points[a][1];
      push(a,dx,dy,f);push(b,dx,dy,-f);
    }
    for(let a=0;a<count;a++)for(let b=a+1;b<count;b++){
      const d=distance(points[a],points[b]);if(d>=1.3*unit)continue;
      const f=.6*(1.3*unit-d)/d,dx=points[b][0]-points[a][0],dy=points[b][1]-points[a][1];
      push(a,dx,dy,-f);push(b,dx,dy,f);
    }
    for(const [a,b] of pairs)for(let i=0;i<count;i++){
      if(i===a||i===b)continue;
      const [ax,ay]=points[a],bx=points[b][0]-ax,by=points[b][1]-ay;
      const t=((points[i][0]-ax)*bx+(points[i][1]-ay)*by)/(bx*bx+by*by||1e-6);
      if(t<=0||t>=1)continue;
      const foot=[ax+t*bx,ay+t*by],d=distance(foot,points[i]);if(d>=.45*unit)continue;
      const f=.8*(.45*unit-d)/d,dx=points[i][0]-foot[0],dy=points[i][1]-foot[1];
      push(i,dx,dy,f);push(a,dx,dy,-f/2);push(b,dx,dy,-f/2);
    }
    const rate=.06*(1-step/steps)+.004,limit=value=>rate*Math.max(-1,Math.min(1,value*4));
    for(let i=0;i<count;i++)if(!fixed.has(i))for(const axis of [0,1])
      points[i][axis]+=limit(force[i][axis]+.08*(home[i][axis]-points[i][axis]));
  }
  return points.map(([x,y])=>[x/unit,y/unit]);
}

export const R=19; // of a node
/** The curved line of an arrow between nodes at a and b. Opposite arrows bend away from
 * each other; `nth` arrows before it already run the same way. Returns the path and
 * its point at 0..1. */
export function curve(a,b,nth=0){
  const length=distance(a,b),bend=Math.min(.17*length,40)*(nth?2.3:1);
  const c=[(a[0]+b[0])/2-(b[1]-a[1])/length*bend,(a[1]+b[1])/2+(b[0]-a[0])/length*bend];
  const toward=(p,gap)=>{const d=distance(p,c);return [p[0]+(c[0]-p[0])/d*gap,p[1]+(c[1]-p[1])/d*gap];};
  const start=toward(a,R+1),end=toward(b,R+3);
  return {d:`M${start} Q${c} ${end}`,at:t=>[0,1].map(i=>(1-t)**2*start[i]+2*t*(1-t)*c[i]+t*t*end[i])};
}
export const strokeWidth=moves=>.8+1.2*Math.sqrt(moves);
/** Arrow heads, for marker-end="url(#arrow-push)" and "url(#arrow-pull)". */
export function arrowHeads(svg){
  const defs=el('defs',{},svg);
  for(const kind of ['push','pull'])el('path',{d:'M0,1 L9,5 L0,9 z',class:`head ${kind}`},
    el('marker',{id:`arrow-${kind}`,viewBox:'0 0 10 10',refX:8.5,refY:5,markerWidth:11,markerHeight:11,orient:'auto',markerUnits:'userSpaceOnUse'},defs));
}

/** Let the wheel zoom and a drag pan `layer`, a group of `width` x `height` inside
 * `svg`. `view` {scale,x,y,moved} outlives a redraw; until the user moves it, the
 * drawing is kept fitted to the panel. Double-click fits it again. */
function zoomable(svg,layer,width,height,view){
  const apply=()=>layer.setAttribute('transform',`translate(${view.x} ${view.y}) scale(${view.scale})`);
  const fitted=()=>Math.min(1.5,svg.clientWidth/width,svg.clientHeight/height);
  const fit=()=>{
    const scale=fitted();if(!scale)return; // the tab is hidden
    Object.assign(view,{scale,x:(svg.clientWidth-width*scale)/2,y:(svg.clientHeight-height*scale)/2,moved:false});apply();
  };
  if(view.moved)apply();
  new ResizeObserver(()=>{if(!view.moved)fit();}).observe(svg);
  svg.addEventListener('wheel',event=>{
    event.preventDefault();
    const box=svg.getBoundingClientRect(),x=event.clientX-box.left,y=event.clientY-box.top;
    const pixels=event.deltaY*(event.deltaMode===1?16:event.deltaMode===2?box.height:1);
    const scale=Math.max(fitted()/2,Math.min(5,view.scale*Math.exp(-pixels*(event.ctrlKey?.01:.0015)))),ratio=scale/view.scale;
    Object.assign(view,{scale,x:x-(x-view.x)*ratio,y:y-(y-view.y)*ratio,moved:true});apply();
  },{passive:false});
  let grab=null;
  svg.addEventListener('pointerdown',event=>{if(event.button===0)grab={x:event.clientX,y:event.clientY,from:{...view},dragged:false};});
  svg.addEventListener('pointermove',event=>{
    if(!grab||!(event.buttons&1))return;
    const dx=event.clientX-grab.x,dy=event.clientY-grab.y;
    if(!grab.dragged&&Math.hypot(dx,dy)<4)return;
    if(!grab.dragged){grab.dragged=true;svg.setPointerCapture(event.pointerId);svg.classList.add('panning');}
    Object.assign(view,{x:grab.from.x+dx,y:grab.from.y+dy,moved:true});apply();
  });
  svg.addEventListener('lostpointercapture',()=>svg.classList.remove('panning'));
  // The click that ends a drag must not change the selection.
  svg.addEventListener('click',event=>{if(grab?.dragged)event.stopPropagation();grab=null;},true);
  svg.addEventListener('dblclick',fit);
}

/** The bodies drawn purple, in the graph and in the flyer: a body itself, or both ends of an arrow. */
export const bodiesOf=item=>!item?[]:item.arrow?[item.arrow.src,item.arrow.dst]:[item.body];

/** Draw into `parent`. `pick({body}|{arrow}|null)` is called on clicks, and `point`
 * likewise while the mouse is over something (null: nothing). `view` keeps the zoom
 * between redraws; `circle` puts the main ring on a circle. Returns the nodes' `points`
 * and `mark(item)`, which marks a body or arrow: only the caller decides what is marked. */
export function drawGraph(parent,graph,view,pick,point,circle){
  const {nodes}=graph,edges=graph.edges.filter(edge=>edge.moves>=.05);
  const margin=R+16,points=layout(nodes,edges,circle);
  const low=[0,1].map(axis=>Math.min(...points.map(point=>point[axis]))),high=[0,1].map(axis=>Math.max(...points.map(point=>point[axis])));
  const span=Math.max(high[0]-low[0],high[1]-low[1],1e-6),scale=Math.max(92,Math.min(240,(480-2*margin)/span));
  const at=points.map(point=>point.map((value,axis)=>(value-low[axis])*scale+margin));
  const svg=el('svg',{role:'img','aria-label':'Carry graph'},parent),layer=el('g',{},svg);
  arrowHeads(svg);
  const lines=el('g',{},layer),circles=el('g',{},layer),labels=el('g',{},layer);
  const parts=[],used=new Map(),heaviest=Math.max(...nodes.map(node=>node.load));
  const mark=current=>{
    const purple=bodiesOf(current);
    svg.classList.toggle('focused',!!current);
    for(const {element,body,arrow} of parts){
      element.classList.toggle('picked',purple.includes(body));
      element.classList.toggle('on',!!current&&(arrow
      ?(current.arrow?current.arrow===arrow:arrow.src===current.body||arrow.dst===current.body)
      :purple.includes(body)));
    }
  };
  const add=(element,item)=>parts.push({element,...item});
  const interactive=(element,item)=>{
    element.addEventListener('pointerenter',()=>point(item));
    element.addEventListener('pointerleave',()=>point(null));
    element.addEventListener('click',event=>{event.stopPropagation();pick(item);});
  };
  for(const arrow of edges){
    const a=at[arrow.src],b=at[arrow.dst],pair=`${arrow.src}>${arrow.dst}`,nth=used.get(pair)||0;used.set(pair,nth+1);
    const {d,at:along}=curve(a,b,nth),middle=along(.5);
    const line=el('path',{d,class:`arrow ${arrow.kind}`,'stroke-width':strokeWidth(arrow.moves),'marker-end':`url(#arrow-${arrow.kind})`},lines);
    const hit=el('path',{d,class:'hit'},lines);
    const label=el('text',{x:middle[0],y:middle[1]+4,class:'count'},labels);
    label.textContent=rounded(arrow.moves);
    add(line,{arrow});add(label,{arrow});interactive(hit,{arrow});
  }
  nodes.forEach((node,body)=>{
    const [x,y]=at[body],group=el('g',{class:`body${node.load===heaviest?' heaviest':''}`},circles);
    el('circle',{cx:x,cy:y,r:R},group);
    el('text',{x,y:y-1,class:'name'},group).textContent=node.name;
    el('text',{x,y:y+12,class:'load'},group).textContent=node.load;
    add(group,{body});interactive(group,{body});
  });
  svg.addEventListener('click',()=>pick(null));
  zoomable(svg,layer,(high[0]-low[0])*scale+2*margin,(high[1]-low[1])*scale+2*margin,view);
  return {mark,points:at};
}
