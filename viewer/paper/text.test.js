import test from 'node:test';
import assert from 'node:assert/strict';
import {toHtml,changes,figureOf} from './text.js';

test('Markdown that the paper uses',()=>{
  assert.equal(toHtml('One *two*\nthree **four** `a*b*`'),'<p>One <em>two</em> three <strong>four</strong> <code>a*b*</code></p>');
  assert.equal(toHtml('- a\n- b\n  more\n\n1. c'),'<ul><li>a</li><li>b more</li></ul>\n<ol><li>c</li></ol>');
  assert.match(toHtml('| a | b |\n|---|---|\n| 1 | 2 |'),/<thead><tr><th>a<\/th><th>b<\/th><\/tr><\/thead><tbody><tr><td>1/);
  assert.equal(toHtml('```\na < b\n```'),'<pre><code>a &lt; b</code></pre>');
  assert.equal(toHtml('A\n### Head'),'<p>A</p>\n<h4>Head</h4>');
  assert.equal(toHtml('2 * 3 * 4 and # no head'),'<p>2 * 3 * 4 and # no head</p>');
  assert.equal(toHtml('::'),'<p>::</p>','a line that is nearly something else does not hang the page');
});
test('text cannot bring its own HTML or scripts',()=>{
  assert.equal(toHtml('<img src=x onerror=alert(1)>'),'<p>&lt;img src=x onerror=alert(1)&gt;</p>');
  assert.ok(!toHtml('[a](javascript:alert(1))').includes('<a'));
  assert.ok(!toHtml('::flyer "><script> | <b>').includes('<script>'));
});
test('figures',()=>{
  assert.deepEqual(figureOf('::flyer flyers/a.flyer | A *flyer*'),{kind:'flyer',what:'flyers/a.flyer',caption:'A *flyer*'});
  assert.match(toHtml('::strip mmmww'),/<figure data-kind="strip" data-what="mmmww">/);
});
test('changes put together give both texts',()=>{
  const a='The piston fires at random.',b='Every piston fires in a random order.',all=changes(a,b);
  assert.equal(all.filter(([sign])=>sign!=='+').map(([,words])=>words).join(''),a);
  assert.equal(all.filter(([sign])=>sign!=='-').map(([,words])=>words).join(''),b);
});
