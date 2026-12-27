// The draft: an outline, the paper itself, and beside every part what its two writers say about it.
import {toHtml,changesHtml,escape} from './text.js';
import {draw} from './figures.js';

const $=id=>document.getElementById(id),make=(tag,className,...inside)=>{const one=document.createElement(tag);if(className)one.className=className;one.append(...inside);return one;};
const button=(text,act,className='',title='')=>{const one=make('button',className,text);one.type='button';one.onclick=act;if(title)one.title=title;return one;};
let paper,here=localStorage.paperHere||null,busy=Promise.resolve();
const parts=new Map(),open=new Map(); // open: what is being written, by the key of its place, so that nothing is lost when the page is drawn again
const diffs=new Set(),byId=id=>paper.nodes.find(node=>node.id===id);
const same=(a,b)=>!!a&&a.title===b.title&&a.text===b.text;
const unseen=node=>!same(node.seen,node);
const asks=node=>paper.talk.filter(thread=>thread.node===node.id&&thread.waits==='author');
const waiting=()=>paper.nodes.filter(node=>asks(node).length||unseen(node));

// To and from the server.
function status(text,error=false){$('status').textContent=text;$('status').classList.toggle('error',error);}
/** One thing after the other, so that a fast second click never overtakes the first. Says whether it worked. */
function send(op){
  return busy=busy.then(async()=>{
    try{
      const response=await fetch('/api/do',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(op)}),answer=await response.json();
      if(answer.nodes)take(answer);
      if(!response.ok)throw Error(answer.error);
      status('Saved');return answer;
    }catch(error){status(error instanceof TypeError?'The server is not running: python paper/paper.py':error.message,true);return null;}
  });
}
async function poll(){
  try{
    const {version}=await (await fetch('/api/version')).json();
    if(version!==paper.version)take(await (await fetch('/api/paper')).json());
    if($('status').classList.contains('error')&&$('status').textContent.startsWith('The server'))status('');
  }catch{status('The server is not running: python paper/paper.py',true);}
  setTimeout(poll,1500);
}

// Drawing. A part is only drawn again when something about it changed, so figures keep playing and the page stays where it is.
function take(next){
  paper=next;
  const list=$('paper'),old=[...list.children],keepAt=here&&parts.get(here)?.element.getBoundingClientRect().top;
  const numbers=[];
  paper.nodes.forEach((node,i)=>{
    numbers.length=node.depth+1;numbers[node.depth]=(numbers[node.depth]||0)+1;
    node.number=numbers.join('.');node.branch=paper.nodes[i+1]?.depth>node.depth;
  });
  // A branch counts as written for readers when something below it is.
  let written=[];
  for(const node of [...paper.nodes].reverse()){node.written=node.kind==='leaf'||written.some(depth=>depth>node.depth);written=written.filter(depth=>depth<=node.depth);if(node.written)written.push(node.depth);}
  paper.nodes.forEach((node,i)=>{
    const threads=paper.talk.filter(thread=>thread.node===node.id),print=JSON.stringify([node,threads]);
    let part=parts.get(node.id);
    if(!part){part={element:make('section','')};part.element.id=node.id;parts.set(node.id,part);}
    if(part.print!==print){part.print=print;drawPart(part,node,threads);}
    if(list.children[i]!==part.element)list.insertBefore(part.element,list.children[i]||null);
  });
  for(const element of old)if(!byId(element.id)){element.remove();parts.delete(element.id);}
  if(!byId(here))here=paper.nodes[0]?.id;
  drawOutline();mark();quotes();
  const now=here&&parts.get(here)?.element.getBoundingClientRect().top;
  if(keepAt!=null&&now!=null&&keepAt>-innerHeight&&keepAt<innerHeight&&Math.abs(now-keepAt)>1)scrollBy({top:now-keepAt,behavior:'instant'});
}
function mark(){
  for(const [id,{element}] of parts)element.classList.toggle('here',id===here);
  for(const link of $('outline').children)link.classList.toggle('here',link.hash===`#${here}`);
  const leaves=paper.nodes.filter(node=>node.kind==='leaf').length,plans=paper.nodes.filter(node=>node.kind==='plan'&&!node.branch).length,left=waiting().length,mine=paper.turn==='author';
  $('progress').textContent=`${leaves} written, ${plans} planned`;
  $('next').textContent=left?`Next · ${left}`:'All seen';$('next').disabled=!left;$('next').classList.toggle('main',!!left);
  $('hand').textContent=mine?'Hand over':'Claude is working';$('hand').classList.toggle('main',mine&&!left);
  $('hand').title=mine?'Your comments and changes go to Claude':'Click to take the paper back';
  let nothing=document.querySelector('.nothing');
  if(!nothing){nothing=make('p','nothing','Nothing is written yet. In Write you see what is planned.');$('paper').after(nothing);}
  nothing.hidden=document.body.dataset.view!=='read'||leaves>0;
}
function drawOutline(){
  $('outline').replaceChildren(...paper.nodes.map(node=>{
    const link=make('a',[node.kind,node.depth?'':'top',node.verdict==='cut'?'cut':'',node.written?'':'unwritten'].join(' '),make('span','',node.depth?node.title:`${node.number}. ${node.title}`),make('span',`mark ${asks(node).length?'asks':unseen(node)?'new':''}`));
    link.href=`#${node.id}`;link.style.setProperty('--depth',node.depth);
    link.onclick=event=>{event.preventDefault();go(node.id);};
    return link;
  }));
}
function drawPart(part,node,threads){
  const {element}=part,texts=JSON.stringify([node.title,node.text,node.depth,node.number,node.kind]);
  element.className=['part',node.kind,node.depth?'':'top',node.verdict==='cut'?'cut':'',node.written?'':'unwritten',node.id===here?'here':''].join(' ');
  if(!part.body){part.body=make('div','body');part.margin=make('aside','margin');element.append(part.body,part.margin);
    element.addEventListener('pointerdown',()=>choose(node.id));}
  if(part.texts!==texts){
    part.texts=texts;
    part.head=make(`h${Math.min(3,node.depth+1)}`,'',node.depth?node.title:`${node.number}. ${node.title}`);
    part.text=make('div','text');part.text.innerHTML=toHtml(node.text);
    for(const figure of part.text.querySelectorAll('figure'))draw(figure);
    part.text.ondblclick=event=>{if(!event.target.closest('canvas,button,a'))edit(node.id);};
  }
  if(!open.has(`edit ${node.id}`))showPart(part,node);
  drawMargin(part,node,threads);
}
function showPart(part,node){
  const facts=make('div','facts'),fact=(text,className)=>facts.append(make('span',className,text));
  if(unseen(node))fact(node.seen?'changed since you saw it':'new','new');
  for(const problem of node.problems)fact(problem,'problem');
  const showing=diffs.has(node.id)&&node.seen&&unseen(node),verdict=(name,text,title)=>{
    const one=button(text,()=>judge(node.id,name),'',title);one.dataset.verdict=name;one.setAttribute('aria-pressed',node.verdict===name);return one;};
  const tools=make('div','tools',
    verdict('go',node.kind==='plan'?'Go on':'Good',node.kind==='plan'?'Grow this plan (G)':'This text is good (G)'),verdict('rework','Rework','Not like this: say why beside it (R)'),verdict('cut','Cut','Leave this out (X)'),
    make('span','gap'));
  if(node.seen&&unseen(node))tools.append(button(showing?'Text':'What changed',()=>{showing?diffs.delete(node.id):diffs.add(node.id);showPart(part,byId(node.id));}));
  tools.append(button('Edit',()=>edit(node.id),'','(E) or double-click the text'),button('Comment',()=>write(node.id),'','(C) or select words first'),
    button('+',async()=>{const made=await send({do:'add',node:node.id});if(made?.made){go(made.made);edit(made.made);}},'small','Add a part of your own below'),
    button('↑',()=>send({do:'move',node:node.id,way:-1}),'small','Move up'),button('↓',()=>send({do:'move',node:node.id,way:1}),'small','Move down'));
  const difference=make('div','text');
  if(showing)difference.innerHTML=changesHtml(`${node.seen.title}\n${node.seen.text}`,`${node.title}\n${node.text}`);
  part.body.replaceChildren(part.head,showing?difference:part.text,facts,tools);
}
const LABEL={question:'Claude asks',pushback:'Claude disagrees',check:'Claude is not sure of this',suggest:'Claude suggests',comment:'You'};
function drawMargin(part,node,threads){
  const holds=part.margin.contains(document.activeElement)&&document.activeElement.dataset.key; // what is being typed stays that way
  const show=threads.filter(thread=>thread.open).map(thread=>drawThread(thread,node)),closed=threads.filter(thread=>!thread.open);
  if(open.has(`comment ${node.id}`))show.unshift(writer(`comment ${node.id}`,'Say it as you would to a friend',(text,{quote=''})=>({do:'comment',node:node.id,text,quote})));
  if(closed.length)show.push(make('details','closed',make('summary','',`${closed.length} dealt with`),...closed.map(thread=>drawThread(thread,node))));
  part.margin.replaceChildren(...show);
  if(holds)part.margin.querySelector(`[data-key="${holds}"]`)?.focus({preventScroll:true});
}
function drawThread(thread,node){
  const say=(className,text)=>make('p',className,text),one=make('div',`thread ${thread.waits||''}`,say('who',LABEL[thread.kind]));
  if(thread.quote)one.append(say('quoted',`“${thread.quote}”`));
  if(thread.text)one.append(say('',thread.text));
  if(thread.kind==='suggest'&&thread.open){const diff=make('p','diff');diff.innerHTML=changesHtml(`${node.title}\n${node.text}`,`${thread.title}\n${thread.new}`);one.append(diff);}
  if(thread.guess)one.append(say('guess',`My guess: ${thread.guess}`));
  for(const reply of thread.replies)one.append(say('who',reply.by==='claude'?'Claude':'You'),say('',reply.text));
  if(!thread.open)return one;
  const key=`reply ${thread.id}`,quick=(text,said)=>button(text,()=>send({do:'reply',thread:thread.id,text:said}));
  if(open.has(key)){one.append(writer(key,'Your answer',text=>({do:'reply',thread:thread.id,text})));return one;}
  const row=make('div','buttons');one.append(row);
  if(thread.waits==='author'){
    if(thread.kind==='question'&&thread.guess&&!thread.replies.length)row.append(quick('Yes, as you guess','Yes, as you guess.'));
    if(thread.kind==='check'&&!thread.replies.length)row.append(quick('It is right','It is right.'));
    if(thread.kind==='pushback'&&!thread.replies.length)row.append(quick('You are right','You are right, change it.'),quick('Keep mine','Keep it as I had it.'));
    if(thread.kind==='suggest')row.append(button('Accept',()=>send({do:'accept',thread:thread.id})),button('Decline',()=>send({do:'close',thread:thread.id})));
  }
  row.append(button(thread.replies.length||thread.kind==='comment'?'Reply':'Answer',()=>{open.set(key,{text:''});redraw(thread.node);focusOn(key);}));
  if(thread.kind!=='suggest')row.append(button('Done',()=>send({do:'close',thread:thread.id}),'','Nothing more to say here'));
  return one;
}
/** A field to write in. What is in it stays in `open` until it is sent or left. */
function writer(key,hint,op){
  const state=open.get(key),field=make('textarea');field.rows=3;field.placeholder=hint;field.value=state.text;field.dataset.key=key;
  const leave=()=>{open.delete(key);redraw(box.closest('.part')?.id||here);};
  const done=async()=>{
    if(!field.value.trim())return leave();
    if(await send(op(field.value,state)))leave();
  };
  field.oninput=()=>{state.text=field.value;};
  field.onkeydown=event=>{if(event.key==='Escape')leave();if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)){event.preventDefault();done();}event.stopPropagation();};
  const box=make('div','thread author');
  if(state.quote)box.append(make('p','quoted',`“${state.quote}”`));
  box.append(field,make('div','buttons',button('Send',done,'main','Ctrl+Enter'),button('Leave',leave,'','Esc')));
  return box;
}
function redraw(id){const part=parts.get(id),node=byId(id);if(part&&node){drawMargin(part,node,paper.talk.filter(thread=>thread.node===id));if(!open.has(`edit ${id}`))showPart(part,node);quotes();}}
const focusOn=key=>document.querySelector(`[data-key="${key}"]`)?.focus();

// What the author does.
function choose(id){if(here!==id){here=localStorage.paperHere=id;mark();}}
function go(id){choose(id);parts.get(id)?.element.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}
function judge(id,name){
  const off=byId(id).verdict===name;
  send({do:'verdict',node:id,verdict:off?null:name});
  if(name==='rework'&&!off)write(id);
}
function write(id,quote=''){
  choose(id);const key=`comment ${id}`,old=open.get(key);
  open.set(key,{text:old?.text||'',quote:quote||old?.quote||''});redraw(id);focusOn(key);
}
function edit(id){
  const part=parts.get(id),node=byId(id),key=`edit ${id}`;
  if(open.has(key))return focusOn(key);
  choose(id);open.set(key,true);
  const title=make('input'),text=make('textarea'),base={title:node.title,text:node.text};
  title.value=node.title;title.setAttribute('aria-label','Title');text.value=node.text;text.dataset.key=key;text.setAttribute('aria-label','Text');
  const leave=()=>{open.delete(key);showPart(part,byId(id));};
  const save=async()=>{
    if(title.value===base.title&&text.value===base.text)return leave();
    if(await send({do:'edit',node:id,title:title.value,text:text.value,base}))return leave();
    // Someone else changed it, or there is no server: the form stays, so nothing is lost.
    const now=byId(id);
    if(!same(base,now)){base.title=now.title;base.text=now.text;note.innerHTML='Claude changed this meanwhile. Saving again keeps yours. Claude’s version:<br>'+escape(now.text).replace(/\n/g,'<br>');}
  };
  const note=make('div','facts'),form=make('div','edit',title,text,make('div','buttons',button('Save',save,'main','Ctrl+Enter'),button('Leave',()=>{if((title.value===base.title&&text.value===base.text)||confirm('Leave without saving?'))leave();},'','Esc')),note);
  form.onkeydown=event=>{event.stopPropagation();if(event.key==='Escape')form.querySelector('.buttons button:last-child').click();if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)){event.preventDefault();save();}};
  part.body.replaceChildren(form);text.focus({preventScroll:true});
}
async function next(){
  // Going on from a part that asks nothing means that it was seen.
  const node=byId(here),position=paper.nodes.findIndex(one=>one.id===here);
  if(node&&unseen(node)&&next.shown===here)await send({do:'see',node:here});
  const all=waiting(),after=all.find(one=>paper.nodes.indexOf(one)>position)||all[0];
  if(after){next.shown=after.id;go(after.id);}
}

// Words that a comment is about are marked in the text.
function rangeOf(root,words){
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),nodes=[];let all='';
  while(walker.nextNode()){nodes.push([all.length,walker.currentNode]);all+=walker.currentNode.data;}
  const from=all.indexOf(words);if(from<0)return null;
  const at=position=>{const [start,node]=nodes.findLast(([start])=>start<=position);return [node,position-start];};
  const range=new Range();range.setStart(...at(from));const [node,offset]=at(from+words.length-1);range.setEnd(node,offset+1);return range;
}
function quotes(){
  if(!globalThis.Highlight)return;
  const ranges=[];
  for(const thread of paper.talk)if(thread.open&&thread.quote&&parts.get(thread.node)?.text){const range=rangeOf(parts.get(thread.node).text,thread.quote);if(range)ranges.push(range);}
  CSS.highlights.set('quoted',new Highlight(...ranges));
}
document.addEventListener('selectionchange',()=>{
  const chosen=getSelection(),words=chosen.toString().trim(),text=chosen.rangeCount&&chosen.getRangeAt(0).commonAncestorContainer,root=text&&(text.closest?text:text.parentElement)?.closest('.body .text'),show=!!words&&!!root&&document.body.dataset.view==='write';
  $('quote').hidden=!show;if(!show)return;
  const at=chosen.getRangeAt(0).getBoundingClientRect();
  $('quote').style.left=`${at.right+scrollX+6}px`;$('quote').style.top=`${at.top+scrollY-4}px`;
  $('quote').onpointerdown=event=>{event.preventDefault();const id=root.closest('.part').id;chosen.removeAllRanges();write(id,words);};
});

function view(name){document.body.dataset.view=localStorage.paperView=name;for(const one of document.querySelectorAll('.switch button'))one.setAttribute('aria-pressed',one.dataset.view===name);if(paper)mark();}
for(const one of document.querySelectorAll('.switch button'))one.onclick=()=>view(one.dataset.view);
$('next').onclick=next;
$('hand').onclick=()=>{
  if(paper.turn!=='author')return send({do:'take back'});
  const count=(name,text)=>{const n=paper.nodes.filter(node=>node.verdict===name).length;return n?`${n} ${text}`:'';},comments=paper.talk.filter(thread=>thread.waits==='claude').length,left=paper.talk.filter(thread=>thread.waits==='author').length;
  $('hand-facts').textContent=[count('go','to go on with'),count('rework','to rework'),count('cut','to cut'),comments&&`${comments} comments or answers`,left&&`${left} questions still open (Claude goes with the guesses)`].filter(Boolean).join(', ')||'You left no comments: Claude goes on as planned.';
  $('hand-dialog').showModal();
};
$('hand-dialog').onclose=()=>{if($('hand-dialog').returnValue==='yes')send({do:'hand over',note:$('hand-note').value}).then(done=>{if(done)$('hand-note').value='';});$('hand-dialog').returnValue='';};
addEventListener('keydown',event=>{
  if(event.ctrlKey||event.metaKey||event.altKey||event.target.closest?.('input,textarea,dialog'))return;
  const at=paper.nodes.findIndex(node=>node.id===here),writing=document.body.dataset.view==='write';
  const keys={n:next,j:()=>paper.nodes[at+1]&&go(paper.nodes[at+1].id),k:()=>paper.nodes[at-1]&&go(paper.nodes[at-1].id),g:()=>judge(here,'go'),r:()=>judge(here,'rework'),x:()=>judge(here,'cut'),e:()=>edit(here),c:()=>write(here,getSelection().toString().trim()),v:()=>view(writing?'read':'write')};
  const act=keys[event.key.toLowerCase()];
  if(act&&(writing||'jkv'.includes(event.key.toLowerCase()))){event.preventDefault();act();}
});
addEventListener('beforeunload',event=>{if([...open].some(([key,state])=>key.startsWith('edit')||state.text))event.preventDefault();});

view(localStorage.paperView==='read'?'read':'write');
take(await (await fetch('/api/paper')).json());
status(paper.note);
if(here&&parts.get(here)&&here!==paper.nodes[0]?.id)parts.get(here).element.scrollIntoView();
poll();
