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

/** All words with `moves` moves in `C` ticks, those with the fewest rests first. */
export function wordsOf(C,moves,limit=400){
  const found=[],rests=word=>{let n=0;for(let t=0;t<C;t++)if(word[t]&&!word[(t+2)%C])n++;return n;};
  // One rest, then two, ...: share the spare ticks out over that many places.
  const build=gaps=>{const word=new Uint8Array(C);let t=0;for(const gap of gaps){word[t]=1;t+=2+gap;}return word;};
  const spare=C-2*moves,seen=new Set();
  const split=(gaps,left,parts)=>{
    if(found.length>=limit*4)return;
    if(gaps.length===moves){
      if(left||parts)return;
      const base=build(gaps);
      for(let r=0;r<C;r++){const word=base.map((_,t)=>base[(t+C-r)%C]),id=word.join('');if(!seen.has(id)){seen.add(id);found.push(word);}}
      return;
    }
    if(left&&parts)for(let gap=parts===1?left:1;gap<=left-(parts-1);gap++)split([...gaps,gap],left-gap,parts-1);
    if(moves-gaps.length>parts)split([...gaps,0],left,parts);
  };
  if(spare<0)return found;
  if(!spare)split([],0,0);
  for(let parts=1;parts<=Math.min(spare,moves)&&found.length<limit;parts++)split([],spare,parts);
  return found.sort((a,b)=>rests(a)-rests(b)).slice(0,limit);
}

/** Find a word for every segment such that each arrow X->Y can make its number of moves
 * of Y, no move is made twice, and every piston has a possible power source.
 * Returns {words, rounds, picks:[{arrow, y, way, sources}]}, or {reason}. `complete` tells
 * whether everything was tried within `budget` ms. */
export function schedule(count,arrows,moves,C,{budget=300,more=false,words=null}={}){
  const began=performance.now(),spare=C-2*moves;
  if(spare<1||!Number.isInteger(C)||!Number.isInteger(moves)||arrows.some(a=>!Number.isInteger(a.moves)))return {reason:'input',complete:false};
  const into=Array.from({length:count},()=>[]),near=Array.from({length:count},()=>[]);
  arrows.forEach((arrow,i)=>{into[arrow.dst].push(i);near[arrow.src].push(i);near[arrow.dst].push(i);});
  if(into.some(list=>list.reduce((sum,i)=>sum+arrows[i].moves,0)!==moves))return {reason:'moves',complete:true};
  const rounds=Math.max(1,Math.ceil(4/spare)),all=(words??wordsOf(C,moves)).map(word=>({word,sum:counts(word)}));
  const ticks=all.map(({word})=>[...word.keys()].filter(t=>word[t]));
  // Ways of every pair of words, the same when both are turned: turn X's word to its first form.
  const ids=new Map(all.map((w,i)=>[w.word.join(''),i])),turn=all.map(({word})=>{
    let best=null;for(let r=0;r<C;r++){const text=word.map((_,t)=>word[(t+r)%C]).join('');if(best===null||text>best.text)best={text,r};}return best;});
  const memo=new Map();
  const table=(a,b,kind)=>{ // ways per tick of a move of Y, in X's turned frame
    const {text,r}=turn[a],y=all[b].word.map((_,t)=>all[b].word[(t+r)%C]),id=`${text}|${y.join('')}|${kind}`;
    let got=memo.get(id);
    if(!got){
      const X={word:Uint8Array.from(text,Number)};X.sum=counts(X.word);const Y={word:y,sum:counts(y)};
      got=Array.from({length:C},(_,t)=>y[t]?ways(X,Y,t,kind,rounds,more):[]);memo.set(id,got);
    }
    return {got,r};
  };
  const at=(a,b,kind,t)=>{const {got,r}=table(a,b,kind);return got[(t-r+C)%C];};
  const turnWay=(way,r)=>{const N=rounds*C,f=t=>(t+r)%N;return {...way,t:(way.t+r)%C,e:f(way.e),moves:way.moves.map(f),byX:way.byX.map(f),byY:way.byY.map(f),race:way.race.map(f)};};
  const pick=Array(count).fill(-1);let steps=0,late=false;
  const tired=()=>late||=!(++steps&63)&&performance.now()-began>budget;
  // Can the arrows into y share out its moves? Arrows from segments without a word can do anything.
  const shared=y=>{
    const left=into[y].map(i=>arrows[i].moves),dead=new Set();
    const go=k=>{
      if(k===moves)return true;
      const key=k+':'+left.join();if(dead.has(key))return false;
      for(let j=0;j<left.length;j++){
        if(!left[j])continue;
        const {src,kind}=arrows[into[y][j]];
        if(pick[src]>=0&&!at(pick[src],pick[y],kind,ticks[pick[y]][k]).length)continue;
        left[j]--;const ok=go(k+1);left[j]++;if(ok)return true;
      }
      dead.add(key);return false;
    };
    return go(0);
  };
  // With every word known: choose arrow, way and power for each move of y.
  const settle=(y,segments)=>{
    const left=into[y].map(i=>arrows[i].moves),mine=ticks[pick[y]],chosen=[];let tries=0;
    const ok=()=>{
      const push=new Map(chosen.map(({way,kind})=>[way.t,kind==='push']));
      return chosen.every(c=>(c.good=c.sources.filter(s=>s.races.every(t=>push.get(t%C)))).length);
    };
    const go=k=>{
      if(++tries>4000)return false;
      if(k===moves)return ok();
      for(let j=0;j<left.length;j++){
        if(!left[j])continue;
        const i=into[y][j],{src,kind}=arrows[i],{got,r}=table(pick[src],pick[y],kind);
        for(const raw of got[(mine[k]-r+C)%C]){
          const way=turnWay(raw,r),from=sources(way,segments,y);
          if(!from.length)continue;
          left[j]--;chosen.push({arrow:i,y,kind,way,sources:from});
          if(go(k+1)){left[j]++;return true;}
          left[j]++;chosen.pop();
        }
      }
      return false;
    };
    return go(0)?chosen.map(({good,kind,...c})=>({...c,sources:good})):null;
  };
  // Segments in the order they hang together, the busiest first.
  const order=[],done=new Set();
  while(order.length<count){
    let best=-1,score=-1;
    for(let i=0;i<count;i++)if(!done.has(i)){
      const s=near[i].filter(a=>done.has(arrows[a].src)||done.has(arrows[a].dst)).length*1000+near[i].length;if(s>score){score=s;best=i;}
    }
    order.push(best);done.add(best);
  }
  let answer=null,timed=false;
  const go=depth=>{
    if(tired())return true;
    if(depth===count){
      timed=true;
      const segments=pick.map(w=>all[w]),picks=[];
      for(let y=0;y<count;y++){const got=settle(y,segments);if(!got)return false;picks.push(...got);}
      answer={words:segments.map(s=>s.word),rounds,picks};return true;
    }
    const i=order[depth],alone=!near[i].some(a=>{const {src,dst}=arrows[a];return pick[src===i?dst:src]>=0;});
    for(let w=0;w<all.length;w++){
      if(alone&&turn[w].r)continue; // the first one may be turned any way
      pick[i]=w;
      const fits=near[i].every(a=>{
        const {src,dst,kind,moves:k}=arrows[a];
        if(pick[src]<0||pick[dst]<0)return true;
        let n=0;for(const t of ticks[pick[dst]])if(at(pick[src],pick[dst],kind,t).length)n++;
        return n>=k;
      })&&[...new Set([i,...near[i].map(a=>arrows[a].dst)])].every(y=>pick[y]<0||shared(y));
      if(fits&&go(depth+1))return true;
    }
    pick[i]=-1;return false;
  };
  go(0);
  return answer?{...answer,complete:true}:{reason:timed?'power':'timing',complete:!late,rounds};
}

/** Pistons that each segment moves along at each of its moves: riders[segment][tick]. */
export function riders({words,rounds,picks},arrows){
  const C=words[0].length,out=words.map(()=>new Uint16Array(C));
  for(const {arrow,way} of picks){
    for(const t of way.byX)out[arrows[arrow].src][t%C]++;
    for(const t of way.byY)out[arrows[arrow].dst][t%C]++;
  }
  return out;
}
