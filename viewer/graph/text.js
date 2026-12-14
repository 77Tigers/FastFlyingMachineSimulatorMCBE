// Graphs as text, for copy and paste and for links:
//   {"segments":{"A":[0,0],"B":[120,0]},"arrows":["A>B 3","B<A 1"],"cycle":12}
// "A>B 3": pistons carried by A push B 3 times per cycle; "B<A 1": pistons carried by B
// pull A once. Positions (and segments that have arrows) may be left out, and so may the
// cycle, in rt, when it is the usual one. tools/graph_pl.mjs reads the same arrows.

/** `graph`: {nodes:[{name,x,y}],arrows:[{src,dst,kind,moves}],cycle}, arrows by name, cycle null when usual. */
export function write({nodes,arrows,cycle}){
  const round=value=>Math.round(value*10)/10;
  return JSON.stringify({segments:Object.fromEntries(nodes.map(({name,x,y})=>[name,[round(x),round(y)]])),
    arrows:arrows.map(({src,dst,kind,moves})=>`${src}${kind==='push'?'>':'<'}${dst} ${Number(moves.toFixed(2))}`),
    ...(cycle?{cycle}:{})});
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
    const [,src,sign,dst,moves]=/^\s*(\w+)\s*([<>])\s*(\w+)\s+(\d*\.?\d+)\s*$/.exec(line)||[];
    if(!src||src===dst||!(moves>0))throw Error(`Bad arrow: ${line}`);
    for(const name of [src,dst])if(!nodes.has(name))add(name);
    const kind=sign==='>'?'push':'pull';arrows.set(src+sign+dst,{src,dst,kind,moves:Number(moves)});
  }
  const cycle=data.cycle??null;
  if(cycle!==null&&!(Number.isFinite(cycle)&&cycle>0))throw Error('Bad cycle');
  return {nodes:[...nodes.values()],arrows:[...arrows.values()],cycle,placed};
}
