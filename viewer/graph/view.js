// Draws a carry graph as SVG, bodies near their (z, y) position in the flyer.
const el=(tag,attributes={},parent)=>{
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const name in attributes)node.setAttribute(name,attributes[name]);
  parent?.append(node);return node;
};
export const rounded=value=>String(Math.round(value*10)/10);
const distance=(a,b)=>Math.hypot(b[0]-a[0],b[1]-a[1])||1e-6;

/** Even out arrow lengths and keep nodes off each other and off other arrows,
 * while staying close to the true positions. Returns points with arrow length ~1. */
function layout(nodes,edges){
  const count=nodes.length,mean=axis=>nodes.reduce((sum,node)=>sum+node[axis],0)/count;
  const cz=mean('z'),cy=mean('y');
  const extent=Math.max(1e-6,...nodes.map(node=>Math.max(Math.abs(node.z-cz),Math.abs(node.y-cy))));
  // Bodies stacked along x start a hair apart, in x order, so they can separate.
  const home=nodes.map((node,i)=>[(node.z-cz)/extent+i*1e-3,(cy-node.y)/extent]);
  const pairs=[...new Set(edges.map(({src,dst})=>src<dst?`${src},${dst}`:`${dst},${src}`))].map(pair=>pair.split(',').map(Number));
  const lengths=pairs.map(([a,b])=>distance(home[a],home[b])).sort((a,b)=>a-b);
  const unit=Math.max(Math.min(.75,2.4/Math.sqrt(count)),lengths[lengths.length>>1]||0);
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
    for(let i=0;i<count;i++)for(const axis of [0,1])
      points[i][axis]+=limit(force[i][axis]+.08*(home[i][axis]-points[i][axis]));
  }
  return points.map(([x,y])=>[x/unit,y/unit]);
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

/** Draw into `parent`. `pick({body}|{arrow}|null)` is called on clicks, and `point`
 * likewise while the mouse is over something (null: nothing). `view` keeps the zoom
 * between redraws. Returns `show(selection)`, which marks a body or arrow as selected. */
export function drawGraph(parent,graph,view,pick,point){
  const {nodes}=graph,edges=graph.edges.filter(edge=>edge.moves>=.05);
  const R=19,margin=R+16,points=layout(nodes,edges);
  const low=[0,1].map(axis=>Math.min(...points.map(point=>point[axis]))),high=[0,1].map(axis=>Math.max(...points.map(point=>point[axis])));
  const span=Math.max(high[0]-low[0],high[1]-low[1],1e-6),scale=Math.max(92,Math.min(240,(480-2*margin)/span));
  const at=points.map(point=>point.map((value,axis)=>(value-low[axis])*scale+margin));
  const svg=el('svg',{role:'img','aria-label':'Carry graph'},parent),layer=el('g',{},svg);
  const defs=el('defs',{},svg);
  for(const kind of ['push','pull'])el('path',{d:'M0,1 L9,5 L0,9 z',class:`head ${kind}`},
    el('marker',{id:`arrow-${kind}`,viewBox:'0 0 10 10',refX:8.5,refY:5,markerWidth:11,markerHeight:11,orient:'auto',markerUnits:'userSpaceOnUse'},defs));
  const lines=el('g',{},layer),circles=el('g',{},layer),labels=el('g',{},layer);
  const parts=[],used=new Map(),heaviest=Math.max(...nodes.map(node=>node.load));
  let selection=null;
  const mark=current=>{
    svg.classList.toggle('focused',!!current);
    for(const {element,body,arrow} of parts){
      element.classList.toggle('picked',body!==undefined&&current?.body===body);
      element.classList.toggle('on',!!current&&(arrow
      ?(current.arrow?current.arrow===arrow:arrow.src===current.body||arrow.dst===current.body)
      :(current.arrow?[current.arrow.src,current.arrow.dst].includes(body):current.body===body)));
    }
  };
  const add=(element,item)=>parts.push({element,...item});
  const interactive=(element,item)=>{
    element.addEventListener('pointerenter',()=>{mark(item);point(item);});
    element.addEventListener('pointerleave',()=>{mark(selection);point(null);});
    element.addEventListener('click',event=>{event.stopPropagation();pick(item);});
  };
  for(const arrow of edges){
    const a=at[arrow.src],b=at[arrow.dst],pair=`${arrow.src}>${arrow.dst}`,nth=used.get(pair)||0;used.set(pair,nth+1);
    const length=distance(a,b),bend=Math.min(.17*length,40)*(nth?2.3:1);
    const c=[(a[0]+b[0])/2-(b[1]-a[1])/length*bend,(a[1]+b[1])/2+(b[0]-a[0])/length*bend];
    const toward=(p,q,gap)=>{const d=distance(p,q);return [p[0]+(q[0]-p[0])/d*gap,p[1]+(q[1]-p[1])/d*gap];};
    const start=toward(a,c,R+1),end=toward(b,c,R+3),d=`M${start} Q${c} ${end}`;
    const line=el('path',{d,class:`arrow ${arrow.kind}`,'stroke-width':.8+1.2*Math.sqrt(arrow.moves),'marker-end':`url(#arrow-${arrow.kind})`},lines);
    const hit=el('path',{d,class:'hit'},lines);
    const label=el('text',{x:.25*start[0]+.5*c[0]+.25*end[0],y:.25*start[1]+.5*c[1]+.25*end[1]+4,class:'count'},labels);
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
  return current=>{selection=current;mark(current);};
}
