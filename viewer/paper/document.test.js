import test from 'node:test';
import assert from 'node:assert/strict';
import {schema,blocksOf,partsIn,store,findWords,changes} from './document.js';

const part=(text,title='Title')=>({id:'a',depth:1,kind:'leaf',title,text}),open=one=>schema.nodes.doc.create(null,blocksOf(one));
test('a part survives being opened and stored',()=>{
  for(const text of ['One *two* **four** `a*b`','- a\n- b\n\n1. c\n2. d','| a | *b* |\n|---|---|\n| 1 | `2` |','```\na < b\n```','A\n\n::flyer flyers/a.flyer | A flyer','::strip front mmw, back wmm','::plan stepper: Two blocks: slide them','::plan picture:','[a](https://b.c)','']){
    const doc=open(part(text));doc.check();
    assert.deepEqual(store(doc,partsIn(doc)[0]),{id:'a',depth:1,title:'Title',text});
  }
});
test('text cannot bring its own HTML or scripts',()=>{
  const doc=open(part('<img src=x onerror=alert(1)> [a](javascript:alert(1))'));
  assert.equal(doc.textContent,'Title<img src=x onerror=alert(1)> [a](javascript:alert(1))');
});
test('words of a comment are found, also across paragraphs',()=>{
  const doc=open(part('One *two* three.\n\nFour.')),[one]=partsIn(doc);
  for(const words of ['two three','three.\nFour']){const {from,to}=findWords(doc,one,words);assert.equal(doc.textBetween(from,to,'\n'),words);}
  assert.equal(findWords(doc,one,'five'),null);
});
test('changes put together give both texts',()=>{
  const a='The piston fires at random.',b='Every piston fires in a random order.',all=changes(a,b);
  assert.equal(all.filter(([sign])=>sign!=='+').map(([,words])=>words).join(''),a);
  assert.equal(all.filter(([sign])=>sign!=='-').map(([,words])=>words).join(''),b);
});
