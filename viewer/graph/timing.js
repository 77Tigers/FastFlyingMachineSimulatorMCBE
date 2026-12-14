// When can every move of a carry graph happen? Time is in rt (1 tick), so any cycle works.
//
// A word is a Uint8Array over the cycle: 1 at the ticks where the segment starts a move
// (each move takes 2 ticks). A piston that X brings to Y is fully described by the offset
// at which X's glue holds it: while a segment that touches the piston starts a move, the
// piston goes along, unless it is busy firing (4 ticks).

/** Moves started before tick t, for t in 0..2C. */
export function counts(word){
  const C=word.length,sum=new Int16Array(2*C+1);
  for(let t=0;t<2*C;t++)sum[t+1]=sum[t]+word[t%C];
  return sum;
}

/** How a piston brought by X can make the move of Y that starts at tick t. `x`, `y` are
 * {word,sum}. A piston needs 4 ticks to fire and 2 for each move, so in a short cycle it
 * fires only once every `rounds` cycles. Ticks of a way run over rounds*C.
 * Each way: {kind, t, rounds, e: extension tick, moves: ticks where the piston starts a move,
 * byX, byY: which of them X / Y carry, own: how many of Y's last moves it rides before
 * firing (`race`: when), while other pistons push Y}.
 * `more`: also try glue of Y beside it, and two glue cells of X in a row. */
export function ways(x,y,t,kind,rounds=1,more=false){
  const C=x.word.length,N=rounds*C,m=x.sum[C]*rounds,pull=kind==='pull',e=((pull?t-2:t)+N)%N,found=[],seen=new Set();
  if(!y.word[t%C]||N<2*m+4)return found;
  const X=tau=>x.word[(e+tau)%C],Y=tau=>y.word[(e+tau)%C];
  const offsets=more?[null,...Array(m+1).keys()]:[null];
  // `ahead` is how far Y's contact is past where it was when the piston acted: a pusher
  // touches it at 0 (it must never be nearer), a sticky piston at 1 (never further).
  const front=pull?1:0,first=pull?-Y(0)-Y(1):0;
  for(const cells of more?[1,2]:[1])for(let hold=0;hold<=m;hold++)for(const beside of offsets)for(const glued of pull?[true]:[true,false]){
    let dx=0,dy=first,p=0,ok=true,last=-2,lastX=-1;const moves=[],byX=[],byY=[];
    for(let tau=0;tau<N&&ok;tau++){
      const goX=X(tau),goY=Y(tau),gap=hold-(dx-p),touchX=gap>=0&&gap<cells,touchY=dy-p===front,besideY=beside!==null&&dy-p===beside;
      if(tau<4){
        // While it fires it cannot be moved. At both ends the order decides, so nothing may try.
        if((tau===0||tau===3)&&((goX&&touchX)||(goY&&besideY&&!(tau===0&&!pull))))ok=false;
        if(tau===3&&goY&&touchY&&(pull||glued))ok=false;
      }else if((goX&&touchX)||(goY&&(besideY||(touchY&&(pull||glued))))){
        if(!pull&&touchY&&!goY)ok=false; // it would shove Y
        if(tau-last<2||tau>N-2)ok=false;
        const at=(e+tau)%N;
        moves.push(at);last=tau;
        if(goX&&touchX){byX.push(at);lastX=tau;}else byY.push(at);
        p++;
      }
      dx+=goX;dy+=goY;
      if(pull?dy-p>1:dy-p<0)ok=false;
    }
    if(!ok||p!==m||lastX<0)continue;
    const race=byY.filter(at=>(at-e+N)%N>lastX),id=moves.join()+'|'+byX.join();
    if(seen.has(id))continue;seen.add(id);
    found.push({kind,t,rounds,e,own:race.length,race,moves,byX,byY});
  }
  return found;
}

/** Where its power can come from: {z, type:'block'|'observer', onY, races: ticks where it is
 * powered but rides Y away instead, because another piston pushed first}.
 * `segments`: {word,sum} of all; `y` the index of the pushed or pulled one. */
export function sources(way,segments,y){
  const C=segments[0].word.length,N=way.rounds*C,{e}=way,mine=new Uint8Array(N),found=[];
  for(const t of way.moves)mine[t]=1;
  segments.forEach(({word},z)=>{
    for(const type of ['block','observer']){
      const on=t=>type==='block'?!word[(t+N-1)%C]:word[(t+N-2)%C];
      if(!on(e))continue;
      let dz=0,p=0,ok=true;const races=[];
      for(let tau=0;tau<N&&ok;tau++){
        const t=(e+tau)%N;
        if((tau===2||tau>3)&&dz===p&&on(t)&&!mine[(t+N-1)%N]){
          if(tau>3&&way.kind==='push'&&way.race.includes(t))races.push(t);else ok=false;
        }
        dz+=word[t%C];p+=mine[t];
      }
      if(ok)found.push({z,type,onY:z===y,races});
    }
  });
  return found;
}
