// How blocks look: shared by the page and the figures of the paper.
import * as THREE from 'three';

export const directions = [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
export function orientBlock(mesh,direction) {
  const turn=Math.PI/2;
  const rotations=[[0,turn,0],[0,-turn,0],[-turn,0,0],[turn,0,0],[0,0,0],[0,Math.PI,0]];
  mesh.rotation.set(...rotations[direction]);
}
// BoxGeometry UVs rotate differently on each side. In local coordinates +Z
// is the output/front edge, so these turns keep every side detail aligned.
const sideTurns=[0,Math.PI,-Math.PI/2,Math.PI/2];
export const decode = cell => ({kind:cell&15,moving:!!(cell&16),direction:(cell>>5)&7,powered:(cell&15)===7&&!!(cell&256),sticky:(cell&15)===9&&!!(cell&256),angry:(cell&15)===9&&!!(cell&512),state:(cell>>10)&3});

// What is made once and used by everything that is drawn. Whoever clears a scene must not dispose of these.
const geometryCache=new Map(),materialCache=new Map();
export const sharedGeometries=new Set(),sharedMaterials=new Set();
const outlineMaterial=new THREE.LineBasicMaterial({color:0x19242a,transparent:true,opacity:.45});sharedMaterials.add(outlineMaterial);
export function geometry(id,create){
  if(!geometryCache.has(id)){const value=create();geometryCache.set(id,value);sharedGeometries.add(value);}
  return geometryCache.get(id);
}
export function standardMaterial(texture,roughness=.84,options={}){
  const id=`${texture.uuid}:${roughness}:${options.transparent||false}:${options.opacity??1}:${options.metalness??0}:${options.depthWrite??true}`;
  if(!materialCache.has(id)){
    const value=new THREE.MeshStandardMaterial({map:texture,roughness,...options});
    materialCache.set(id,value);sharedMaterials.add(value);
  }
  return materialCache.get(id);
}
export function box(w=1,h=1,d=1){return geometry(`box:${w}:${h}:${d}`,()=>new THREE.BoxGeometry(w,h,d));}
export function glassGeometry(mask){
  return geometry(`glass:${mask}`,()=>{
    const source=box(),result=new THREE.BufferGeometry(),indices=[];
    for(const name of ['position','normal','uv'])result.setAttribute(name,source.getAttribute(name));
    for(let face=0;face<6;face++)if(mask&(1<<face)){
      const group=source.groups[face];
      for(let i=group.start;i<group.start+group.count;i++)indices.push(source.index.getX(i));
    }
    result.setIndex(indices);result.computeBoundingSphere();return result;
  });
}

// Small, local canvas textures: Minecraft-like material cues without bundled game assets.
const textures = new Map();
export function faceTexture(style) {
  if(textures.has(style)) return textures.get(style);
  const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;
  const ctx=canvas.getContext('2d');
  const fill=(color,x,y,w,h)=>{ctx.fillStyle=color;ctx.fillRect(x,y,w,h);};
  const frame=(outer,inner)=>{fill(outer,0,0,64,64);fill(inner,5,5,54,54);};
  if(style==='arm') {
    frame('#5d5b51','#b99369');
    fill('#d5b486',10,10,44,7);fill('#816443',10,26,44,6);
    fill('#c5a077',10,38,44,16);
  } else if(style==='rod-shaft') {
    fill('#e4e5dc',0,0,64,64);
    fill('#fafaf1',5,0,19,64);fill('#c4c9c4',50,0,14,64);
  } else if(style==='rod-base') {
    frame('#8c9697','#e9ede9');
    fill('#fcfdf7',10,10,44,11);fill('#c8d0cd',10,44,44,10);
  }
  // Fine pixel variation keeps the surfaces legible without visual noise.
  for(let y=0;!style.startsWith('rod-')&&y<64;y+=8)for(let x=0;x<64;x+=8) {
    const hash=(x*17+y*31+style.length*19)%13;
    if(hash===0){ctx.fillStyle='rgba(255,255,255,.055)';ctx.fillRect(x,y,8,8);}
    if(hash===7){ctx.fillStyle='rgba(0,0,0,.045)';ctx.fillRect(x,y,8,8);}
  }
  const texture=new THREE.CanvasTexture(canvas);
  texture.magFilter=THREE.NearestFilter;texture.minFilter=THREE.NearestFilter;
  texture.colorSpace=THREE.SRGBColorSpace;
  textures.set(style,texture);return texture;
}
function headTexture(sticky) {
  const id=`head:${Number(sticky)}`;
  if(textures.has(id))return textures.get(id);
  const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;
  const ctx=canvas.getContext('2d');
  const fill=(color,x,y,w,h)=>{ctx.fillStyle=color;ctx.fillRect(x,y,w,h);};
  fill('#6b543d',0,0,64,64);
  fill('#bd9362',5,5,54,54);
  fill('#dfb980',11,11,42,42);
  fill(sticky?'#4e9b5c':'#b88b55',17,17,30,30);
  fill(sticky?'#8bd794':'#e8c487',21,21,22,22);
  const texture=new THREE.CanvasTexture(canvas);
  texture.magFilter=THREE.NearestFilter;texture.minFilter=THREE.NearestFilter;
  texture.colorSpace=THREE.SRGBColorSpace;
  textures.set(id,texture);return texture;
}
export function pistonTexture(face,block,powered) {
  const id=`piston:${face}:${Number(block.sticky)}:${Number(powered)}:${Number(block.angry)}:${block.state}`;
  if(textures.has(id))return textures.get(id);
  const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;
  const ctx=canvas.getContext('2d');
  const fill=(color,x,y,w,h)=>{ctx.fillStyle=color;ctx.fillRect(x,y,w,h);};
  if(face<4){ctx.translate(32,32);ctx.rotate(sideTurns[face]);ctx.translate(-32,-32);}
  fill('#3e4945',0,0,64,64);
  fill('#87948a',5,5,54,54);
  if(face==='front') {
    fill('#a87849',8,8,48,48);
    fill('#ddba80',13,13,38,38);
    if(block.sticky) {
      fill('#387c48',19,19,26,26);
      fill('#77cf81',22,22,20,20);
    } else {
      fill('#bd8e58',19,19,26,26);
      fill('#e8c28a',22,22,20,20);
    }
  } else if(face<4) {
    // The front head slice belongs to the cube only when fully retracted.
    if(block.state===0){
      fill('#ac7e4e',5,5,13,54);
      fill(block.sticky?'#79d587':'#d7b37b',5,5,7,54);
    }else if(block.sticky)fill('#79d587',49,19,5,23);
    fill('#53615a',18,28,40,7);
  } else if(face==='interior') {
    fill('#59675e',5,5,54,54);
    fill('#33473e',23,23,18,18);
  } else {
    fill('#59675e',11,11,42,42);
    fill('#aeb8a8',19,19,26,26);
  }
  if(face<4) {
    // Built-in status strips stay on the piston as it rotates: green is sticky,
    // gold is powered, red is angry, and one of four teeth marks its state.
    fill(powered?'#f6d86f':'#596159',22,10,14,5);
    fill(block.angry?'#f26c63':'#596159',41,10,14,5);
    for(let i=0;i<4;i++)fill(i===block.state?'#f3e0ab':'#657168',22+i*9,46,6,6);
  } else if(face==='front') {
    fill(powered?'#f4d66a':'#56635d',6,6,11,6);
    fill(block.angry?'#eb665d':'#56635d',47,6,11,6);
    for(let i=0;i<4;i++)fill(i===block.state?'#e9d3a1':'#56635d',19+i*7,50,5,5);
  }
  // Extended bases are 3/4-block deep. Crop away their missing front quarter
  // before UV mapping, keeping the status marks and frame at natural scale.
  let image=canvas;
  if(face<4&&block.state!==0){
    const cropped=document.createElement('canvas');cropped.width=64;cropped.height=64;
    const source=[[16,0,48,64],[0,0,48,64],[0,0,64,48],[0,16,64,48]][face];
    cropped.getContext('2d').drawImage(canvas,...source,0,0,64,64);
    image=cropped;
  }
  const texture=new THREE.CanvasTexture(image);
  texture.magFilter=THREE.NearestFilter;texture.minFilter=THREE.NearestFilter;
  texture.colorSpace=THREE.SRGBColorSpace;
  textures.set(id,texture);return texture;
}
export function observerTexture(face,powered) {
  const id=`observer:${face}:${Number(powered)}`;
  if(textures.has(id))return textures.get(id);
  const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;
  const ctx=canvas.getContext('2d');
  const fill=(color,x,y,w,h)=>{ctx.fillStyle=color;ctx.fillRect(x,y,w,h);};
  if(face<4){ctx.translate(32,32);ctx.rotate(sideTurns[face]);ctx.translate(-32,-32);}
  fill('#343c40',0,0,64,64);fill('#68757a',4,4,56,56);
  for(let y=8;y<56;y+=12)for(let x=8+(y%24?4:0);x<56;x+=16){
    fill('#829095',x,y,12,7);fill('#4a565c',x,y+7,12,2);
  }
  if(face===4) {
    // +Z is the redstone output, not the detecting face.
    fill('#343d42',8,8,48,48);fill('#a4b1b0',12,12,40,40);
    fill('#30383b',17,17,30,30);fill(powered?'#f0524b':'#713b3e',20,20,24,24);
    fill(powered?'#ffaba0':'#a16a69',25,25,14,14);
    for(const x of [7,51])for(const y of [7,51])fill('#c0c7bf',x,y,6,6);
  } else if(face===5) {
    // One broad frame, lots of pale face, and a readable expression.
    fill('#30393c',8,8,48,48);fill('#d6ded8',12,12,40,40);
    if(powered){
      fill('#38434a',18,20,10,12);fill('#38434a',36,20,10,12);
      fill('#eef5ec',21,22,3,3);fill('#eef5ec',39,22,3,3);
      ctx.fillStyle='#38434a';ctx.beginPath();ctx.ellipse(32,42,7,8,0,0,Math.PI*2);ctx.fill();
      fill('#b8c7c1',29,40,6,5);
      fill('#e78b83',14,37,8,4);fill('#e78b83',42,37,8,4);
    }else{
      fill('#38434a',19,25,8,8);fill('#38434a',37,25,8,8);
      fill('#8aa2a1',21,26,3,3);fill('#8aa2a1',39,26,3,3);
      fill('#536264',26,42,12,4);
    }
  } else {
    // Arrow points toward local +Z, the observer's redstone power source.
    fill('#354044',8,13,48,38);fill('#8a999a',11,16,42,32);
    // Single silhouette avoids a triangle overlapping a rectangular shaft.
    ctx.fillStyle=powered?'#ef675d':'#45575d';
    ctx.beginPath();ctx.moveTo(8,32);ctx.lineTo(27,17);ctx.lineTo(27,25);
    ctx.lineTo(53,25);ctx.lineTo(53,39);ctx.lineTo(27,39);
    ctx.lineTo(27,47);ctx.closePath();ctx.fill();
  }
  const texture=new THREE.CanvasTexture(canvas);
  texture.magFilter=THREE.NearestFilter;texture.minFilter=THREE.NearestFilter;
  texture.colorSpace=THREE.SRGBColorSpace;
  textures.set(id,texture);return texture;
}
export function plainTexture(kind) {
  const id=`plain:${kind}`;
  if(textures.has(id))return textures.get(id);
  const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;
  const ctx=canvas.getContext('2d');
  const fill=(color,x,y,w,h)=>{ctx.fillStyle=color;ctx.fillRect(x,y,w,h);};
  const palettes={
    1:['#70c979','#97e5a0','#429755'],2:['#dcae5d','#f0ce87','#ad7b39'],
    3:['#9ca5a4','#c1c9c4','#707b79'],4:['#e4f3f2','#f7fffd','#c8e0e2'],
    5:['#49365e','#8d69a7','#302944'],6:['#a13d43','#c35a59','#702b35'],
  };
  const [base,light,dark]=palettes[kind];fill(base,0,0,64,64);
  for(let y=0;y<64;y+=8)for(let x=0;x<64;x+=8){
    const hash=(x*13+y*19+kind*29)%11;
    if(kind!==1&&kind!==2&&kind!==6&&hash===0)fill(light,x,y,8,8);
    if(kind!==1&&kind!==2&&kind!==6&&hash===8)fill(dark,x,y,8,8);
  }
  if(kind===1){
    // No per-block rim: touching slime cubes read as one connected mass.
    fill('#79d382',0,0,64,64);
    fill('#80d78a',12,15,22,17);
    fill('#75ce7e',35,38,19,14);
  } else if(kind===2){
    // Honey uses the same connected, borderless pattern in amber.
    fill('#e3bc70',0,0,64,64);
    fill('#e9c377',12,15,22,17);
    fill('#dcb36a',35,38,19,14);
  } else if(kind===3){
    fill('#6c7877',0,0,64,5);fill('#cbd1cb',4,5,56,5);
    fill('#737e7c',0,58,64,6);fill('#d0d5cf',10,18,34,4);
  } else if(kind===4){
    fill('#e9f6f4',0,0,64,64);
    fill('#d3e8e7',0,0,64,2);fill('#d3e8e7',0,0,2,64);
    fill('#c9e0e1',62,0,2,64);fill('#c9e0e1',0,62,64,2);
    fill('#fbfffe',12,12,20,3);fill('#f4fffd',12,15,3,17);
  } else if(kind===5){
    // Dark-purple glazed-terracotta-inspired quarter spirals.
    fill('#34283f',0,0,64,64);
    fill('#5d4375',5,5,54,54);
    fill('#332940',10,10,44,44);
    fill('#8e6da3',10,10,31,7);fill('#8e6da3',10,10,7,31);
    fill('#a783b6',23,22,30,7);fill('#a783b6',46,22,7,30);
    fill('#75558c',22,35,30,7);fill('#75558c',22,35,7,18);
    fill('#c29dc9',28,27,8,8);
    fill('#4a335c',5,46,15,13);fill('#4a335c',44,5,15,13);
  } else if(kind===6){
    // Interlocking redstone tiles, with no horizontal banding.
    fill('#97383e',0,0,64,64);
    fill('#b64a4c',5,6,21,21);fill('#c35755',30,4,26,15);
    fill('#7e3039',40,20,18,19);fill('#a94144',7,34,26,23);
    fill('#c65956',33,42,22,15);fill('#d0675e',17,17,11,11);
    fill('#762c35',28,26,12,14);fill('#d06b61',47,24,8,8);
  }
  const texture=new THREE.CanvasTexture(canvas);
  texture.magFilter=THREE.NearestFilter;texture.minFilter=THREE.NearestFilter;
  texture.colorSpace=THREE.SRGBColorSpace;
  textures.set(id,texture);return texture;
}
function movingTexture(base) {
  const id=`moving:${base.uuid}`;
  if(textures.has(id))return textures.get(id);
  const canvas=document.createElement('canvas');canvas.width=base.image.width;canvas.height=base.image.height;
  const ctx=canvas.getContext('2d');
  ctx.drawImage(base.image,0,0);
  ctx.fillStyle='rgba(255,255,255,.10)';
  ctx.fillRect(0,0,canvas.width,canvas.height);
  const texture=new THREE.CanvasTexture(canvas);
  texture.magFilter=THREE.NearestFilter;texture.minFilter=THREE.NearestFilter;
  texture.colorSpace=THREE.SRGBColorSpace;
  textures.set(id,texture);return texture;
}
function displayedTexture(base,moving) {return moving?movingTexture(base):base;}
function faceMaterials(block,powered=false) {
  const observer=block.kind===7;
  return [0,1,2,3,4,5].map(index=>standardMaterial(
    displayedTexture(observer?observerTexture(index,block.powered)
      :pistonTexture(index===4?(block.state===0?'front':'interior'):index===5?'back':index,block,powered),block.moving),.84));
}

function headMaterials(sticky,moving) {
  return [0,1,2,3,4,5].map(index=>standardMaterial(
    displayedTexture(index===0?headTexture(sticky):faceTexture('arm'),moving)));
}
/** What a piston has pushed out: a shaft and a plate, or a plain block if it is not known which piston it belongs to. */
export function armObject(block,direction,sticky=false) {
  const wood=standardMaterial(displayedTexture(faceTexture('arm'),block.moving));
  if(direction===undefined)return new THREE.Mesh(box(.78,.78,.78),wood);
  const group=turned([1,0,0],direction);
  const shaft=new THREE.Mesh(box(1.15,.25,.25),wood);shaft.position.x=-.245;group.add(shaft);
  const plate=new THREE.Mesh(box(.17,1,1),headMaterials(sticky,block.moving));plate.position.x=.415;group.add(plate);
  return group;
}
/** The same while it goes out or in: whoever draws it moves the shaft and the plate. */
export function halfwayHead(block) {
  const group=turned([1,0,0],block.direction);
  const shaft=new THREE.Mesh(box(.74,.24,.24),standardMaterial(displayedTexture(faceTexture('arm'),block.moving)));
  const plate=new THREE.Mesh(box(.18,1,1),headMaterials(block.sticky,block.moving));
  group.add(shaft,plate);
  return {group,shaft,plate};
}
function turned(from,direction) {
  const group=new THREE.Group();
  group.quaternion.setFromUnitVectors(new THREE.Vector3(...from),new THREE.Vector3(...directions[direction]));
  return group;
}
function rodObject(block) {
  const group=turned([0,1,0],block.direction);
  const white=standardMaterial(displayedTexture(faceTexture('rod-shaft'),block.moving),.76,{metalness:0});
  const baseMaterial=standardMaterial(displayedTexture(faceTexture('rod-base'),block.moving),.7,{metalness:0});
  const base=new THREE.Mesh(box(.42,.18,.42),baseMaterial);base.position.y=-.36;group.add(base);
  const shaft=new THREE.Mesh(box(.22,.66,.22),white);shaft.position.y=.02;group.add(shaft);
  const tip=new THREE.Mesh(box(.3,.12,.3),white);tip.position.y=.39;group.add(tip);
  return group;
}
export function plainMaterial(block) {
  const glass=block.kind===4;
  return standardMaterial(displayedTexture(plainTexture(block.kind),block.moving),.73,{metalness:.03,transparent:glass,opacity:glass?.42:1,depthWrite:!glass});
}
/** Any block but the arm of a piston, around its own middle. */
export function blockObject(block,powered=false,glassMask=63) {
  if(block.kind===8)return rodObject(block);
  const faced=block.kind===7||block.kind===9;
  if(!faced)return new THREE.Mesh(block.kind===4?glassGeometry(glassMask):box(),plainMaterial(block));
  const shortened=block.kind===9&&block.state!==0,depth=shortened?.75:1,group=new THREE.Group();
  const mesh=new THREE.Mesh(box(1,1,depth),faceMaterials(block,powered&&!block.moving));
  orientBlock(mesh,block.direction);
  if(shortened)mesh.position.addScaledVector(new THREE.Vector3(...directions[block.direction]),-.125);
  const outline=new THREE.LineSegments(geometry(`block-outline:${depth}`,()=>new THREE.EdgesGeometry(box(1.002,1.002,depth+.002))),outlineMaterial);
  outline.position.copy(mesh.position);outline.rotation.copy(mesh.rotation);
  group.add(mesh,outline);
  return group;
}
/** A floor with a line around every block and every chunk, which fades out far from the camera. */
export function groundObject(camera) {
  const material=new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,
      uniforms:{cameraPositionWorld:{value:camera.position},phase:{value:new THREE.Vector2()}},
      vertexShader:'varying vec3 worldPoint; void main(){worldPoint=(modelMatrix*vec4(position,1.0)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(worldPoint,1.0);}',
      fragmentShader:'varying vec3 worldPoint;uniform vec3 cameraPositionWorld;uniform vec2 phase;const float strength=.25;void main(){vec2 p=worldPoint.xz;vec2 width=max(fwidth(p),vec2(.001));vec2 d=abs(fract(p)-.5)/width;float grid=1.0-min(min(d.x,d.y),1.0);vec2 chunk=abs(fract((p+phase+.5)/16.0+.5)-.5)*16.0/width;float border=1.0-min(min(chunk.x,chunk.y)/2.2,1.0);float fade=1.0-smoothstep(18.0,85.0,length(p-cameraPositionWorld.xz));float alpha=max(grid*strength,border*strength*1.9)*fade;gl_FragColor=vec4(.25,.42,.46,alpha);}' });
  const ground=new THREE.Mesh(new THREE.PlaneGeometry(240,240),material);
  ground.rotation.x=-Math.PI/2;
  return ground;
}
