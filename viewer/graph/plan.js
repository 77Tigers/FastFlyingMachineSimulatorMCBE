// What the constructor (tools/src/construct, in Rust) gets: the timing of a graph as text.
import {ways,allWays,counts} from './timing.js?v=__GRAPH_HASH__';

/** The timing as text: every arrow with its number of moves, the word of every segment, then every move that an arrow
 * could make and all ways that its piston can spend the cycle (tick by tick: the segment that carries it, 0 1 2 ... as
 * letters from '0' on; then how long power keeps it out after it fired). */
const letter=segment=>String.fromCharCode(48+segment);
function wayLines(segments,src,y,t,kind,all){
  const seen=new Set();
  for(const way of all?allWays(segments,src,y,t,kind):ways(segments[src],segments[y],t,kind,1,true)){
    const text=Array(segments[y].word.length).fill('.');
    // Where others carry it any segment may, so it does not matter which one is written there.
    for(const u of way.rest)text[u]=letter(src);
    for(const u of way.byY)text[u]=letter(y);for(const u of way.byX)text[u]=letter(src);
    seen.add(`way ${text.join('')} ${way.hold}`);
  }
  return [...seen];
}
function movesText(words,arrows,all){
  const C=words[0].length,lines=[],segments=words.map(word=>({word,sum:counts(word)}));
  for(const {src,dst,kind} of arrows)for(let t=0;t<C;t++)if(words[dst][t]){
    const found=wayLines(segments,src,dst,t,kind,all);
    if(found.length)lines.push(`move ${dst} ${t} ${kind} ${src}`,...found);
  }
  return [...words.map(word=>`word ${[...word].join('')}`),...lines].join('\n')+'\n';
}
export function timingText({words,rounds,picks},arrows){
  // Pistons that fire once in several cycles: those together are one long cycle.
  const long=words.map(word=>Uint8Array.from({length:rounds*word.length},(_,t)=>word[t%word.length]));
  return arrows.map(({src,dst,kind,moves})=>`arrow ${dst} ${kind} ${src} ${rounds*moves}\n`).join('')+movesText(long,arrows,picks.some(({way,by})=>way.hold||by.length));
}

/** The same when only the words are given: every push and pull that the pistons of any segment could make. */
export function freeText(words){
  const all=words.map((_,i)=>i);
  return movesText(words,all.flatMap(dst=>all.filter(src=>src!==dst).flatMap(src=>['push','pull'].map(kind=>({src,dst,kind})))),true);
}
