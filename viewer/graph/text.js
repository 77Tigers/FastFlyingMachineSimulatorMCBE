// Graphs as text, for copy and paste and for links:
//   {"segments":{"A":[0,0],"B":[120,0]},"arrows":["A>B 3","B<A 1"],"moves":4,"cycle":12}
// "A>B 3": pistons carried by A push B 3 times per cycle; "B<A 1": pistons carried by B
// pull A once. "A-dot1", "C-dot1", "dot1>B 3": A or C may bring them. Positions (and segments that have arrows) may be left out, and so may the
// cycle, in rt, when it is the usual one, and the moves that every segment should get, when that is the most that one gets. tools/graph_pl.mjs reads the same arrows.

/** Dots are the nodes with a name like dot1, and the arrows to them are lines. */
export const isDot=name=>/^dot\d+$/.test(name),isLine=({kind})=>kind==='line';

/** `graph`: {nodes:[{name,x,y}],arrows:[{src,dst,kind,moves}],moves,cycle}, arrows by name, moves and cycle null when usual. Arrows of kind 'line' go to dots (see estimate.js). */
export function write({nodes,arrows,moves,cycle}){
  const round=value=>Math.round(value*10)/10;
  return JSON.stringify({segments:Object.fromEntries(nodes.map(({name,x,y})=>[name,[round(x),round(y)]])),
    arrows:arrows.map(({src,dst,kind,moves})=>kind==='line'?`${src}-${dst}`:`${src}${kind==='push'?'>':'<'}${dst} ${Number(moves.toFixed(2))}`),
    ...(moves?{moves}:{}),...(cycle?{cycle}:{})});
}

/** The graph in `text`, with placed:false if a position is missing. Throws a message for the user. */
export function read(text){
  let data;
  try{data=JSON.parse(text);}catch{throw Error('That is not a graph');}
  if(!data||typeof data!=='object'||!Array.isArray(data.arrows??[])||!(data.segments||data.arrows))throw Error('That is not a graph');
  const nodes=new Map(),arrows=new Map();let placed=true;
  const add=(name,at)=>{
    if(!/^\w+$/.test(name))throw Error(`Bad segment name: ${name}`);
    const ok=Array.isArray(at)&&at.length===2&&at.every(Number.isFinite);placed&&=ok;
    nodes.set(name,{name,x:ok?at[0]:0,y:ok?at[1]:0});
  };
  for(const name in data.segments)add(name,data.segments[name]);
  for(const line of data.arrows??[]){
    const [,from,to]=/^\s*(\w+)-(\w+)\s*$/.exec(line)||[];
    if(from&&from!==to){
      for(const name of [from,to])if(!nodes.has(name))add(name);
      arrows.set(`${from}-${to}`,{src:from,dst:to,kind:'line',moves:0});continue;
    }
    const [,src,sign,dst,moves]=/^\s*(\w+)\s*([<>])\s*(\w+)\s+(\d*\.?\d+)\s*$/.exec(line)||[];
    if(!src||src===dst||!(moves>0))throw Error(`Bad arrow: ${line}`);
    for(const name of [src,dst])if(!nodes.has(name))add(name);
    const kind=sign==='>'?'push':'pull';arrows.set(src+sign+dst,{src,dst,kind,moves:Number(moves)});
  }
  // Lines go from segments to dots, and nothing else goes to a dot, or from it to one of its own segments.
  for(const arrow of arrows.values()){
    const {src,dst}=arrow;
    if(isLine(arrow)?isDot(src)||!isDot(dst):isDot(dst)||arrows.has(`${dst}-${src}`))throw Error(`Bad arrow: ${src} to ${dst}`);
  }
  const [moves,cycle]=['moves','cycle'].map(name=>{
    const value=data[name]??null;
    if(value!==null&&!(Number.isFinite(value)&&value>0))throw Error(`Bad ${name}`);
    return value;
  });
  return {nodes:[...nodes.values()],arrows:[...arrows.values()],moves,cycle,placed};
}
