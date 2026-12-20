// The constructor (tools/src/construct, in Rust) for tools in JavaScript: compiled like for the page, if it changed since the last time.
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {instance,estimator} from '../viewer/graph/constructor.js';

const path=name=>fileURLToPath(new URL(`../${name}`,import.meta.url)),target='wasm32-unknown-unknown';
execFileSync('cargo',['rustc','--release','--quiet','--manifest-path',path('tools/Cargo.toml'),'--target-dir',path('target'),'--target',target,'--lib','--crate-type','cdylib'],
  {stdio:['ignore','ignore','inherit']});
const running=await instance(await WebAssembly.compile(readFileSync(path(`target/${target}/release/fastflyer_tools.wasm`))));

/** See `estimator` in viewer/graph/constructor.js. */
export const estimate=estimator(running);
/** All words with so many moves in a cycle, as texts of 0 and 1, those with the fewest rests first; at most `limit` of them. */
export function wordsOf(cycle,moves,limit=400){
  running.call('gc_words',cycle,moves,limit);
  return new TextDecoder().decode(running.output()).split(' ').filter(Boolean);
}
/** The text for the constructor when only the words are given: the pistons of any segment may push or pull any other. */
export const freeText=words=>words.map(word=>`word ${[...word].join('')}\n`).join('');
