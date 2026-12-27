// The figures of the paper. `draw` fills the .drawing of a <figure data-kind data-what>.
import * as THREE from 'three';
import {parseFlyer} from '../flyer-io.js?v=__IO_HASH__';
import {loadWasm,runEngine} from '../engine.js?v=__ENGINE_HASH__';
import {decode,directions,box,blockObject,plainMaterial,halfwayHead,groundObject} from '../look.js?v=__LOOK_HASH__';

const key=pos=>pos.join(','),place=text=>text.split(',').map(Number);
let engine; // loads with the first flyer

export function draw(figure){
  const {kind,what}=figure.dataset,into=figure.querySelector('.drawing');
  if(kind==='flyer')return flyer(into,what);
  if(kind==='strip')return strip(into,what);
  if(kind==='steps')return steps(into,what);
  into.className='drawing planned';into.textContent=kind==='plan'?`Picture to make: ${what}`:`Unknown picture: ${kind}`;
}

/** `A mmmww, B wwmmm`: when segments move. A piston can also fire (F) and be busy with that (x). */
function strip(into,what){
  into.className='drawing strip';
  const table=document.createElement('table'),rows=what.split(',').map(row=>{const all=row.trim().split(/\s+/),word=all.pop();return [all.join(' '),word];});
  for(const [name,word] of rows){
    const row=table.insertRow(),head=document.createElement('th');head.textContent=name;row.append(head);
    for(const letter of word||''){const cell=row.insertCell();cell.textContent=letter;cell.className=letter.toLowerCase();}
  }
  into.append(table);
}

// One renderer for all flyers on the page: a browser only allows a few. Each flyer copies its picture to a canvas of its own.
const shared={renderer:null,shown:new Set(),frame:0};
const seen=new IntersectionObserver(entries=>{
  for(const {target,isIntersecting} of entries){
    if(isIntersecting)shared.shown.add(target.player);else shared.shown.delete(target.player);
  }
  if(shared.shown.size&&!shared.frame)shared.frame=requestAnimationFrame(animate);
},{rootMargin:'80px'});
function animate(now){
  shared.frame=0;
  for(const player of shared.shown)if(!player)shared.shown.delete(player);else if(player.canvas.isConnected)player.show(now);else{seen.unobserve(player.canvas);shared.shown.delete(player);}
  if(shared.shown.size)shared.frame=requestAnimationFrame(animate);
}

class Player{
  static SPEEDS=[[1.5,'Slow'],[4,'Normal'],[10,'Real time']]; // ticks per second
  constructor(canvas,bytes){
    this.canvas=canvas;this.speed=1;this.playing=false;this.progress=1;this.last=0;
    this.states=[{bytes,origin:[0,0,0]}];this.first=0;this.tick=0; // the states of the last ticks, of which the oldest is number `first`
    this.turn={side:-.55,up:.5};
    this.scene=new THREE.Scene();this.scene.background=new THREE.Color(0x050c19);
    const light=new THREE.DirectionalLight(0xffffff,2.2);light.position.set(-5,12,8);
    this.camera=new THREE.PerspectiveCamera(32,1,.1,2000);this.floor=groundObject(this.camera);
    this.content=new THREE.Group();this.scene.add(new THREE.AmbientLight(0xffffff,2.2),light,this.floor,this.content);
    this.build();
    const all=new THREE.Box3().setFromPoints(this.cells.map(({pos})=>new THREE.Vector3(...pos)));
    this.size=all.getSize(new THREE.Vector3()).length()+2;this.middle=all.getCenter(new THREE.Vector3());
    this.floor.position.y=all.min.y-.55;this.start=this.middle.x;this.x=this.middle.x;
    this.dirty=true;
    canvas.addEventListener('pointerdown',event=>canvas.setPointerCapture(event.pointerId));
    canvas.addEventListener('pointermove',event=>{
      if(!canvas.hasPointerCapture(event.pointerId))return;
      this.turn.side-=event.movementX*.008;this.turn.up=Math.min(1.5,Math.max(-1.2,this.turn.up+event.movementY*.008));this.dirty=true;
    });
  }
  step(way){
    this.tick=Math.max(this.first,this.tick+way);
    if(this.tick-this.first>=this.states.length){
      const last=this.states.at(-1),next=runEngine(last.bytes,this.tick,true);
      this.states.push({bytes:next.bytes,origin:last.origin.map((value,i)=>value-next.shift[i])});
      if(this.states.length>200){this.states.shift();this.first++;}
    }
    this.build();this.progress=way>0?0:1;this.dirty=true;
  }
  /** What stands where at this tick, as three objects, and which of them are on their way. */
  build(){
    const {bytes,origin}=this.states[this.tick-this.first],file=parseFlyer(bytes),own=pos=>pos.map((value,i)=>value+origin[i]);
    for(const object of this.content.children)if(object.isInstancedMesh)object.dispose();
    this.content.clear();this.moving=[];this.heads=[];
    this.cells=[...file.cells].map(([at,cell])=>({at,pos:own(place(at)),block:decode(cell)}));
    const on=new Map(),of=new Map(this.cells.map(({at,block})=>[at,block]));
    for(const [owner,members] of file.pistonLists){
      const piston=of.get(owner);if(!piston)continue;
      const way=directions[piston.direction].map(value=>piston.state===3?-value:value);
      for(const member of members)on.set(member,way);
    }
    const plain=new Map();
    for(const {at,pos,block} of this.cells){
      if(block.kind===10)continue; // arms are drawn with their pistons
      const way=block.moving&&on.get(at);
      if(block.kind===9&&block.state){const head=halfwayHead(block);head.group.position.set(...pos);this.content.add(head.group);this.heads.push({...head,state:block.state});if(way)this.moving.push({object:head.group,pos,way});}
      if(way||[4,7,8,9].includes(block.kind)){
        const object=blockObject(block);object.position.set(...pos);this.content.add(object);
        if(way)this.moving.push({object,pos,way});
      }else{const id=`${block.kind}:${block.moving}`;plain.has(id)||plain.set(id,[]);plain.get(id).push({pos,block});}
    }
    const matrix=new THREE.Matrix4();
    for(const group of plain.values()){
      const mesh=new THREE.InstancedMesh(box(),plainMaterial(group[0].block),group.length);
      group.forEach(({pos},i)=>mesh.setMatrixAt(i,matrix.makeTranslation(...pos)));
      this.content.add(mesh);
    }
    this.target=this.cells.reduce((sum,{pos})=>sum+pos[0],0)/this.cells.length;
  }
  show(now){
    const passed=Math.min(.1,(now-this.last)/1000);this.last=now;
    const rate=Player.SPEEDS[this.speed][0];
    if(this.progress<1){this.progress=Math.min(1,this.progress+passed*rate);this.dirty=true;}
    if(this.playing&&this.progress>=1){this.step(1);this.told?.();}
    const width=this.canvas.clientWidth,height=this.canvas.clientHeight,scale=Math.min(2,devicePixelRatio);
    if(this.canvas.width!==Math.round(width*scale)||this.canvas.height!==Math.round(height*scale)){this.canvas.width=Math.round(width*scale);this.canvas.height=Math.round(height*scale);this.dirty=true;}
    if(Math.abs(this.target-this.x)>.01){this.x+=(this.target-this.x)*Math.min(1,passed*rate*.6);this.dirty=true;}
    if(!this.dirty||!width)return;
    this.dirty=false;
    for(const {object,pos,way} of this.moving)object.position.set(...pos.map((value,i)=>value-way[i]*(1-this.progress)));
    for(const {shaft,plate,state} of this.heads){ // out during state 1, in during state 3
      const out=state===1?this.progress:state===3?1-this.progress:1,middle=.5+out*.91,start=.13,end=middle-.09;
      shaft.position.x=(start+end)/2;shaft.scale.x=(end-start)/.74;plate.position.x=middle;
    }
    const far=this.size*(2.05+Math.max(0,1.6-width/height)),{side,up}=this.turn,centre=new THREE.Vector3(this.x,this.middle.y,this.middle.z);
    this.camera.aspect=width/height;this.camera.updateProjectionMatrix();
    this.camera.position.set(centre.x+far*Math.cos(up)*Math.sin(side),centre.y+far*Math.sin(up),centre.z+far*Math.cos(up)*Math.cos(side));
    this.camera.lookAt(centre);
    this.floor.position.x=this.camera.position.x;this.floor.position.z=this.camera.position.z;
    shared.renderer||=new THREE.WebGLRenderer({antialias:true});
    shared.renderer.setPixelRatio(scale);shared.renderer.setSize(width,height,false);
    shared.renderer.render(this.scene,this.camera);
    this.canvas.getContext('2d').drawImage(shared.renderer.domElement,0,0,this.canvas.width,this.canvas.height);
  }
}

async function load(canvas,path){
  engine||=loadWasm('../fastflyer.wasm?v=__WASM_HASH__');
  const [response]=await Promise.all([fetch(`../${path}`),engine]);
  if(!response.ok)throw Error(`There is no ${path}`);
  seen.observe(canvas);
  return canvas.player=new Player(canvas,new Uint8Array(await response.arrayBuffer()));
}
function stage(into){
  into.className='drawing flyer';
  const canvas=document.createElement('canvas');canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Blocks in 3D. Drag to look around');
  into.append(canvas);return canvas;
}
const failed=(into,error)=>{into.className='drawing planned';into.replaceChildren(`This cannot be shown: ${error.message}`);};

/** `file; at the start; what tick 0 does; what tick 1 does; ..`: a few ticks, each with a line that says what happens. */
async function steps(into,what){
  const [path,...says]=what.split(';').map(part=>part.trim()),canvas=stage(into),row=document.createElement('div'),said=document.createElement('div');
  row.className='ticks';said.className='said';into.append(row,said);
  try{
    const player=await load(canvas,path),buttons=says.map((_,i)=>{
      const one=document.createElement('button');one.type='button';one.textContent=i?`tick ${i-1}`:'before';one.onclick=()=>go(i);row.append(one);return one;
    });
    const go=i=>{ // the blocks move while they get to a later tick, one tick at a time
      while(player.tick>i)player.step(-1);
      while(player.tick<i)player.step(1);
      said.textContent=says[i];buttons.forEach((one,j)=>one.setAttribute('aria-pressed',i===j));
    };
    go(0);
  }catch(error){failed(into,error);}
}

async function flyer(into,path){
  const canvas=stage(into),controls=document.createElement('div');controls.className='controls';into.append(controls);
  try{
    const player=await load(canvas,path);
    const button=(text,label,act)=>{const one=document.createElement('button');one.type='button';one.textContent=text;one.title=label;one.setAttribute('aria-label',label);one.onclick=act;controls.append(one);return one;};
    const count=document.createElement('span');count.className='count';
    const tell=player.told=()=>{
      play.textContent=player.playing?'Pause':'Play';back.disabled=player.tick<=player.first;
      count.textContent=`tick ${player.tick} · ${Math.round(player.target-player.start)} blocks`;
    };
    const stop=way=>{player.playing=false;player.step(way);tell();};
    const play=button('Play','Play or pause',()=>{player.playing=!player.playing;tell();});play.style.width='64px';
    const back=button('‹','One tick back',()=>stop(-1));button('›','One tick on',()=>stop(1));
    const speed=button('Normal','Speed',()=>{player.speed=(player.speed+1)%Player.SPEEDS.length;speed.textContent=Player.SPEEDS[player.speed][1];});speed.style.width='82px';
    controls.append(count);tell();
  }catch(error){failed(into,error);}
}
