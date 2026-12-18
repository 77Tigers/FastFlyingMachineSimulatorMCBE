// When can every move of a carry graph happen? Time is in rt (1 tick), so any cycle works.
//
// A word is a Uint8Array over the cycle: 1 at the ticks where the segment starts a move
// (each move takes 2 ticks). A piston that X brings to Y is fully described by the offset
// at which X's glue holds it: while a segment that touches the piston starts a move, the
// piston goes along, unless it is busy firing (4 ticks).

const STEPS=150000,AGAIN=20,CLIMB=4000,MANY=30; // MANY: ways to share out the moves of a segment that are tried at the end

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
 * byX, byY: which of them X / Y carry (both if both touch it: either may go first), own: how many of Y's last moves it rides before
 * firing (`race`: when), while other pistons push Y, cells: glue cells of X in a row that hold
 * it (1 or 2), beside: where a glue cell of Y beside it is, or null}.
 * `more`: also try glue of Y beside it, and two glue cells of X in a row.
 * `track`: the piston moves at exactly these ticks after it starts to fire; where neither X nor Y carries it, other
 * segments do (`rest`: when). X still has to bring it: of the last moves, those that X does not make are made by Y.
 * `hold`: for so many ticks more than needed it has power and stays out. */
export function ways(x,y,t,kind,rounds=1,more=false,track=null,hold=0){
  const C=x.word.length,N=rounds*C,m=x.sum[C]*rounds,pull=kind==='pull',fire=4+hold,e=((pull?t-2-hold:t)+N)%N,found=[],seen=new Set();
  if(!y.word[t%C]||N<2*m+fire)return found;
  const X=tau=>x.word[(e+tau)%C],Y=tau=>y.word[(e+tau)%C];
  const offsets=more?[null,...Array(m+1).keys()]:[null];
  // `ahead` is how far Y's contact is past where it was when the piston acted: a pusher
  // touches it at 0 (it must never be nearer), a sticky piston at 1 (never further).
  const front=pull?1:0;let first=0;if(pull)for(let tau=0;tau<fire-2;tau++)first-=Y(tau);
  for(const cells of more?[1,2]:[1])for(let from=track?-m:0;from<=m;from++)for(const beside of offsets)for(const glued of pull?[true]:[true,false]){
    let dx=0,dy=first,p=0,ok=true,last=-2,lastX=-1,lastRest=-1;const moves=[],byX=[],byY=[],rest=[];
    for(let tau=0;tau<N&&ok;tau++){
      const goX=X(tau),goY=Y(tau),gap=from-(dx-p),touchX=gap>=0&&gap<cells,touchY=dy-p===front,besideY=beside!==null&&dy-p===beside;
      const onX=goX&&touchX,onY=goY&&(besideY||(touchY&&(pull||glued)));
      if(tau<fire){
        // While it fires it cannot be moved. At both ends the order decides, so nothing may try.
        if((tau===0||tau===fire-1)&&((goX&&touchX)||(goY&&besideY&&!(tau===0&&!pull))))ok=false;
        if(tau===fire-1&&goY&&touchY&&(pull||glued))ok=false;
      }else if(track&&!track.includes(tau)){
        if(onX||onY)ok=false;
      }else if(onX||onY||track){
        if(!pull&&touchY&&(onX||!onY))ok=false; // it would shove Y, or X would if it goes first
        if(tau-last<2||tau>N-2)ok=false;
        const at=(e+tau)%N;
        moves.push(at);last=tau;
        if(onX){byX.push(at);lastX=tau;}
        if(onY)byY.push(at);
        if(!onX&&!onY){rest.push(at);lastRest=tau;}
        p++;
      }
      dx+=goX;dy+=goY;
      if(pull?dy-p>1:dy-p<0)ok=false;
    }
    if(!ok||p!==m||lastX<=lastRest||(track&&!rest.length))continue;
    const race=byY.filter(at=>(at-e+N)%N>lastX),id=[moves,byX,byY,rest].join('|');
    if(seen.has(id))continue;seen.add(id);
    found.push({kind,t,rounds,e,hold,own:race.length,race,moves,byX,byY,rest,cells,beside});
  }
  return found;
}

const TRACKS=12,HOLD=3;
/** What else a piston that makes m moves in a cycle of C can do: stay out for longer, and be carried by other segments for
 * a part of the cycle. Then the ticks at which it moves have to be known: all choices, or none if there are too many. */
function choices(C,m){
  const all=[];
  for(let hold=0;hold<=Math.max(0,Math.min(HOLD,C-2*m-4));hold++){
    const found=[],go=(from,track)=>{
      if(track.length===m){found.push(track);return;}
      for(let tau=from;tau<=C-2*(m-track.length)&&found.length<=TRACKS;tau++)go(tau+2,[...track,tau]);
    };
    go(4+hold,[]);
    for(const track of [null,...found.length>TRACKS?[]:found])all.push({track,hold});
  }
  return all;
}
/** The ways of ways(), and also those with the choices above. */
export function allWays(segments,x,y,t,kind){
  const {word,sum}=segments[x],C=word.length,e=kind==='pull'?t-2:t;
  return choices(C,sum[C]).filter(({track,hold})=>!track||track.every(tau=>segments.some(({word})=>word[(e-(kind==='pull')*hold+tau+C)%C])))
    .flatMap(({track,hold})=>ways(segments[x],segments[y],t,kind,1,true,track,hold));
}

/** Where its power can come from: {z, type:'block'|'observer', onY, races: ticks where it is
 * powered but rides Y away instead, because another piston pushed first}.
 * `segments`: {word,sum} of all; `y` the index of the pushed or pulled one. */
export function sources(way,segments,y){
  const C=segments[0].word.length,N=way.rounds*C,{e}=way,off=2+way.hold,mine=new Uint8Array(N),found=[];
  for(const t of way.moves)mine[t]=1;
  segments.forEach(({word},z)=>{
    for(const type of ['block','observer']){
      const on=t=>type==='block'?!word[(t+N-1)%C]:word[(t+N-2)%C];
      if(!on(e))continue;
      let dz=0,p=0,ok=true;const races=[];
      for(let tau=0;tau<N&&ok;tau++){
        const t=(e+tau)%N;
        if(tau>1&&tau<off&&(dz!==p||!on(t)))ok=false; // it stays out as long as it has power
        if((tau===off||tau>off+1)&&dz===p&&on(t)&&!mine[(t+N-1)%N]){
          if(tau>off&&way.kind==='push'&&way.race.includes(t))races.push(t);else ok=false;
        }
        dz+=word[t%C];p+=mine[t];
      }
      if(ok)found.push({z,type,onY:z===y,races});
    }
  });
  return found;
}

/** Who can carry a piston while neither X nor Y does: lists of {z, ticks}, each the fewest segments that do it. One glue
 * block of Z holds it as long as both move at the same ticks; whenever Z moves while that touches the piston, it goes along. */
function carriers(way,segments){
  if(!way.rest.length)return [[]];
  const C=segments[0].word.length,after=t=>(t-way.e+C)%C,moves=way.moves.map(after);
  // Per segment and tick (after it fired) at which that moves: how far it is past the piston.
  const past=segments.map(({word,sum})=>Array.from({length:C},(_,tau)=>word[(way.e+tau)%C]?sum[way.e+tau]-moves.filter(u=>u<tau).length:null));
  // The moves that the block of a segment makes with the piston, if it is beside it at tick t.
  const held=past.map(list=>Object.fromEntries(way.rest.filter(t=>list[after(t)]!==null).map(t=>{
    const together=[...list.keys()].filter(tau=>list[tau]===list[after(t)]);
    return [t,together.every(tau=>moves.includes(tau)||(tau>0&&tau<3+way.hold))?way.rest.filter(u=>together.includes(after(u))):[]];
  })));
  let lists=[{left:way.rest,by:[]}];
  while(lists[0].left.length){
    const next=lists.flatMap(({left,by})=>held.flatMap((of,z)=>{
      const ticks=of[left[0]]??[];return ticks.length?[{left:left.filter(t=>!ticks.includes(t)),by:[...by,{z,ticks}]}]:[];
    }));
    if(!next.length)return [];
    const least=Math.min(...next.map(({left})=>left.length));lists=next.filter(({left})=>left.length===least).slice(0,6);
  }
  return lists.map(({by})=>by);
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

const WORDS=400,FEW=120,tables=new Map();
/** All words of a cycle and what the pistons between two segments with given words can do. Kept
 * between calls: it depends on the cycle only, not on the graph. */
function tablesOf(C,moves,more){
  const id=`${C}|${moves}|${more}`;
  if(tables.has(id))return tables.get(id);
  const rounds=Math.max(1,Math.ceil(4/(C-2*moves))),words=wordsOf(C,moves,WORDS),all=words.map(word=>({word,sum:counts(word)}));
  const ticks=all.map(({word})=>[...word.keys()].filter(t=>word[t])),ids=new Map(words.map((word,i)=>[word.join(''),i]));
  // A pair of words is the same when both are turned: turn X's word to its first form.
  const turn=words.map(word=>{
    let best=null;for(let r=0;r<C;r++){const text=word.map((_,t)=>word[(t+r)%C]).join('');if(best===null||text>best.text)best={text,r};}return best;});
  const turned=(a,b)=>{
    const {text,r}=turn[a],y=words[b].map((_,t)=>words[b][(t+r)%C]);
    return {text,r,y,key:`${text}|${y.join('')}`};
  };
  const extra=more>1&&rounds===1?choices(C,moves):[{track:null,hold:0}];
  const waysOf=(text,word,kind,t)=>{
    const x=Uint8Array.from(text,Number),pair=[{word:x,sum:counts(x)},{word,sum:counts(word)}];
    return extra.flatMap(({track,hold})=>ways(...pair,t,kind,rounds,more>0,track,hold));
  };
  const full=new Map(),least=new Map();
  /** Ways for Y's move at tick t, when X has word a and Y has word b. */
  const at=(a,b,kind,t)=>{
    const {text,r,y,key}=turned(a,b),from=(t-r+C)%C,id=`${key}|${kind}|${from}`,N=rounds*C,f=u=>(u+r)%N;
    if(!full.has(id))full.set(id,waysOf(text,y,kind,from));
    return full.get(id).map(way=>({...way,t,e:f(way.e),moves:way.moves.map(f),byX:way.byX.map(f),byY:way.byY.map(f),race:way.race.map(f),rest:way.rest.map(f)}));
  };
  /** The fewest pistons that ride along with X (first C numbers) and Y (next C) at each tick, if
   * k of Y's moves are made this way. `can`: which of Y's moves. Null if fewer than k can. */
  const rides=(a,b,kind,k)=>{
    const {text,r,y,key}=turned(a,b),id=`${key}|${kind}`;
    let got=least.get(id);
    if(!got){
      got={ticks:[],sums:[]};
      for(let t=0;t<C;t++)if(y[t]){
        const found=waysOf(text,y,kind,t);if(!found.length)continue;
        const low=new Uint8Array(2*C).fill(255);
        for(const way of found){
          const one=new Uint8Array(2*C);for(const u of way.byX)one[u%C]++;for(const u of way.byY)one[C+u%C]++;
          for(let i=0;i<2*C;i++)if(one[i]<low[i])low[i]=one[i];
        }
        got.ticks.push({t,low});
      }
      least.set(id,got);
    }
    const back=`${r}|${k}`;
    return got.sums[back]??=got.ticks.length<k?{sum:null}:{can:new Set(got.ticks.map(({t})=>(t+r)%C)),sum:Uint8Array.from({length:2*C},(_,i)=>{
      const from=(i%C-r+C)%C+(i<C?0:C);
      return got.ticks.map(({low})=>low[from]).sort((p,q)=>p-q).slice(0,k).reduce((p,q)=>p+q,0);
    })};
  };
  /** The same whatever word the other end has: per word of the segment at `end` (0: X, 1: Y).
   * With many words that takes too long: then none. */
  const always=new Map(),none=new Uint8Array(C),anyway=(kind,k,end)=>{
    const id=`${kind}|${k}|${end}`;
    if(!always.has(id))always.set(id,words.length>FEW?words.map(()=>none):words.map((_,w)=>{
      const low=new Uint8Array(C).fill(255);let some=false;
      for(let o=0;o<words.length;o++){
        const {sum}=end?rides(o,w,kind,k):rides(w,o,kind,k);if(!sum)continue;
        some=true;for(let t=0;t<C;t++)if(sum[end*C+t]<low[t])low[t]=sum[end*C+t];
      }
      return some?low:null;
    }));
    return always.get(id);
  };
  const made={rounds,words,all,ticks,ids,first:turn.map(({r})=>!r),at,rides,anyway,short:words.length<WORDS&&(more<2||extra.some(({track})=>track))};
  if(tables.size>7)tables.delete(tables.keys().next().value);
  tables.set(id,made);return made;
}

/** Find a word for every segment such that each arrow X->Y can make its number of moves
 * of Y, no move is made twice, and every piston has a possible power source. A segment that
 * gets fewer moves is unfinished: something that is not in the graph makes the others.
 * Returns {words, rounds, picks:[{arrow, y, way, sources}]}, or {reason}.
 * With `weigh`, the lightest of all timings: {blocks: what each segment weighs without pistons,
 * power: power blocks to share out, limit: timing -> its push limit, sum: timing -> the weight of all segments together}.
 * `avoid`: timings to leave out, each a list of words. `prefer`: a word per segment (or none) to try first. `more`: the ways that are used, 1: with more glue, 2: also pistons that
 * stay out for longer, or that segments at neither end of the arrow carry for a part of the cycle (in a pick, `by`: who, when).
 * `complete` tells whether that is certain, or if it stopped after `steps`: a number of steps
 * and not a time, so that everyone gets the same answer. */
export function schedule(count,arrows,moves,C,{steps=STEPS,more=0,weigh=null,avoid=[],prefer=[]}={}){
  const spare=C-2*moves;
  if(spare<1||!Number.isInteger(C)||!Number.isInteger(moves)||arrows.some(a=>!Number.isInteger(a.moves)))return {reason:'input',complete:false};
  const into=Array.from({length:count},()=>[]),near=Array.from({length:count},()=>[]);
  arrows.forEach((arrow,i)=>{into[arrow.dst].push(i);near[arrow.src].push(i);near[arrow.dst].push(i);});
  const free=into.map(list=>list.reduce((left,i)=>left-arrows[i].moves,moves)),unfinished=free.some(n=>n>0);
  if(free.some(n=>n<0))return {reason:'moves',complete:true};
  const {rounds,words,all,ticks,ids,first,at,rides,anyway,short}=tablesOf(C,moves,more);
  const pick=Array(count).fill(-1);let work=0,most=steps;
  // Can the arrows into y share out its moves? Arrows from segments without a word can do anything.
  const shared=y=>{
    const left=into[y].map(i=>arrows[i].moves),dead=new Set();let other=free[y];
    const can=into[y].map(i=>pick[arrows[i].src]<0?null:rides(pick[arrows[i].src],pick[y],arrows[i].kind,arrows[i].moves).can);
    const go=k=>{
      if(k===moves)return true;
      const key=k+':'+left.join();if(dead.has(key))return false;
      for(let j=0;j<left.length;j++){
        if(!left[j]||(can[j]&&!can[j].has(ticks[pick[y]][k])))continue;
        left[j]--;const ok=go(k+1);left[j]++;if(ok)return true;
      }
      if(other){other--;const ok=go(k+1);other++;if(ok)return true;}
      dead.add(key);return false;
    };
    return go(0);
  };
  // With every word known: choose arrow, way and power for each move of y. In an unfinished
  // graph (`dark`) the power may come from a segment that is not there yet. `every`: goes on and puts all choices in there.
  const settle=(y,segments,dark=false,every=null)=>{
    const left=into[y].map(i=>arrows[i].moves),mine=ticks[pick[y]],chosen=[];let tries=0,other=free[y];
    const ok=()=>{
      // Pistons that have power at the same time fire in any order, so they must do the same: pushers of one arrow.
      const push=new Map(chosen.map(({way,kind,arrow})=>[way.t,kind==='push'?arrow:null]));
      return chosen.every(c=>(c.good=c.sources.filter(s=>s.races.every(t=>push.get(t%C)===c.arrow))).length||dark);
    };
    const picked=()=>chosen.map(({good,kind,...c})=>({...c,sources:good}));
    const go=k=>{
      if(++tries>4000)return false;
      if(k===moves){
        if(!ok())return false;
        every?.push(picked());return !every||every.length>=MANY;
      }
      for(let j=0;j<left.length;j++){
        if(!left[j])continue;
        const i=into[y][j],{src,kind}=arrows[i];
        for(const way of at(pick[src],pick[y],kind,mine[k])){
          const from=sources(way,segments,y);
          if(!from.length&&!dark)continue;
          for(const by of carriers(way,segments)){
            left[j]--;chosen.push({arrow:i,y,kind,way,by,sources:from});
            if(go(k+1)){left[j]++;return true;}
            left[j]++;chosen.pop();
          }
        }
      }
      if(other){other--;if(go(k+1)){other++;return true;}other++;}
      return false;
    };
    const found=go(0)?picked():null;
    work+=tries/8;
    return found||!unfinished||dark?found:settle(y,segments,true);
  };
  // Segments in the order they hang together, the busiest first.
  const order=[],done=new Set(),roots=new Set();
  while(order.length<count){
    let best=-1,score=-1;
    for(let i=0;i<count;i++)if(!done.has(i)){
      const s=near[i].filter(a=>done.has(arrows[a].src)||done.has(arrows[a].dst)).length*1000+near[i].length;if(s>score){score=s;best=i;}
    }
    if(score<1000)roots.add(best);
    order.push(best);done.add(best);
  }
  // The least that segment i can weigh with word w, given the words chosen so far.
  const lightest=(i,w)=>{
    const total=new Uint16Array(C);
    for(const a of near[i]){
      const {src,dst,kind,moves:k}=arrows[a],end=dst===i?1:0,other=pick[end?src:dst];
      const sum=other<0?anyway(kind,k,end)[w]:(end?rides(other,w,kind,k):rides(w,other,kind,k)).sum;
      if(!sum)return Infinity;
      const from=other<0?0:end*C;for(let t=0;t<C;t++)total[t]+=sum[from+t];
    }
    return (weigh?.blocks[i]??0)+Math.max(...total);
  };
  const fits=limit=>low.every(load=>load<=limit)&&low.reduce((room,load)=>room+limit-load,0)>=(weigh?.power??0);
  // The words that could make it lightest first.
  // A preferred word goes first: of timings that are equally good, the search keeps the first it finds.
  const liked=order.map(i=>prefer[i]?ids.get(Array.from(prefer[i]).join('')):undefined);
  let options=order.map((i,d)=>words.map((_,w)=>[lightest(i,w),w]).filter(([load])=>load<Infinity)
    .sort((a,b)=>(b[1]===liked[d])-(a[1]===liked[d])||a[0]-b[0]||a[1]-b[1]).map(([,w])=>w));
  const low=Array(count).fill(0);order.forEach((i,d)=>{low[i]=Math.min(...options[d].map(w=>lightest(i,w)));});
  if(low.includes(Infinity))return {reason:'timing',complete:short,rounds};
  let floor=Math.max(...low);while(!fits(floor))floor++;
  let answer=null,best=Infinity,timed=false;
  const refused=segments=>avoid.some(list=>list.every((word,i)=>word.join()===segments[i].word.join()));
  /** Try every word for the segments from `depth` on. True: stop. */
  const go=depth=>{
    if(++work>most)return true;
    if(depth===count){
      timed=true;work+=30*count; // weighing a timing takes long
      const segments=pick.map(w=>all[w]),picks=[];
      if(refused(segments))return false;
      for(let y=0;y<count;y++){const got=settle(y,segments);if(!got)return false;picks.push(...got);}
      const timing={words:segments.map(s=>s.word),rounds,picks},limit=weigh?weigh.limit(timing):0;
      if(!answer||limit<best){answer=timing;best=limit;}
      return best<=floor;
    }
    const i=order[depth],touched=[...new Set([i,...near[i].flatMap(a=>[arrows[a].src,arrows[a].dst])])].filter(j=>j===i||pick[j]>=0);
    const before=touched.map(j=>low[j]),depthOf=j=>order.indexOf(j);
    // Neighbours without a word yet that must still have one that fits.
    const next=[...new Set(near[i].flatMap(a=>[arrows[a].src,arrows[a].dst]))].filter(j=>pick[j]<0&&j!==i);
    const open=j=>{const d=depthOf(j);for(const w of options[d]){work++;if(lightest(j,w)<best)return true;}return false;};
    let stop=false;
    for(const w of options[depth]){
      if(roots.has(i)&&!first[w]&&w!==liked[depth])continue; // the first one may be turned any way
      work+=touched.length;pick[i]=w;
      touched.forEach(j=>{low[j]=lightest(j,pick[j]);});
      if(touched.every(j=>low[j]<Infinity)&&(best===Infinity||fits(best-1))
        &&touched.every(shared)&&next.every(open)&&go(depth+1)){stop=true;break;}
    }
    pick[i]=-1;touched.forEach((j,n)=>{low[j]=before[n];});
    return stop;
  };
  go(0);
  // Too many words to try them all: start again a few times with the words in a slightly other order, as the first segments
  // kept theirs all the time.
  const tired=work>steps,list=options;
  for(let run=1,random=1;tired&&run<=AGAIN&&best>floor;run++){
    options=list.map(words=>words.map((w,i)=>{random=random*48271%2147483647;return [10*i/words.length+random/2147483647,w];}).sort((a,b)=>a[0]-b[0]).map(([,w])=>w));
    most=work+steps/2/AGAIN;go(0);
  }
  // Then change the word of one segment at a time, while that makes it lighter.
  if(answer&&weigh&&best>floor&&tired){
    answer.words.forEach((word,i)=>{pick[i]=ids.get(word.join(''));});
    let sum=weigh.sum(answer),left=CLIMB;
    for(let before=Infinity;sum<before;){
      before=sum;
      order.forEach((i,d)=>{
        const around=[...new Set([i,...near[i].flatMap(a=>[arrows[a].src,arrows[a].dst])])],moved=[...new Set([i,...near[i].map(a=>arrows[a].dst)])];
        for(const w of list[d]){
          const was=pick[i];if(w===was||--left<0)continue;
          pick[i]=w;let timing=null;
          if(around.every(j=>lightest(j,pick[j])<=best)&&moved.every(shared)){
            const segments=pick.map(v=>all[v]),got=moved.map(y=>settle(y,segments));
            if(got.every(Boolean)&&!refused(segments))timing={...answer,words:segments.map(one=>one.word),picks:[...answer.picks.filter(p=>!moved.includes(p.y)),...got.flat()]};
          }
          const now=timing?weigh.sum(timing):Infinity,limit=now<sum?weigh.limit(timing):Infinity;
          if(limit<=best){sum=now;answer=timing;best=limit;}else pick[i]=was;
        }
      });
    }
  }
  // The arrows can share out the moves of a segment in several ways: take lighter ones, segment by segment, while there are any.
  if(answer&&weigh&&best>floor){
    const segments=answer.words.map(word=>({word,sum:counts(word)}));
    answer.words.forEach((word,i)=>{pick[i]=ids.get(word.join(''));});
    const choices=segments.map((_,y)=>{const every=[];settle(y,segments,false,every);return every;});
    for(let before=Infinity;best<before;){
      before=best;
      choices.forEach((list,y)=>list.forEach(mine=>{
        const timing={...answer,picks:[...answer.picks.filter(p=>p.y!==y),...mine]},limit=weigh.limit(timing);
        if(limit<best){answer=timing;best=limit;}
      }));
    }
  }
  const complete=best<=floor||(!tired&&short);
  return answer?{...answer,complete}:{reason:timed?'power':'timing',complete,rounds};
}

/** Pistons that each segment moves along at each of its moves: riders[segment][tick]. */
export function riders({words,rounds,picks},arrows){
  const C=words[0].length,out=words.map(()=>new Uint16Array(C));
  for(const {arrow,way,by} of picks){
    for(const {z,ticks} of by)for(const t of ticks)out[z][t%C]++;
    for(const t of way.byX)out[arrows[arrow].src][t%C]++;
    for(const t of way.byY)out[arrows[arrow].dst][t%C]++;
  }
  return out;
}
