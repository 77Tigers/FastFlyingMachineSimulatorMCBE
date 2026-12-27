// The draft: one document to write in, an outline to move parts with, and comments beside the words they are about.
import {EditorState,Plugin,PluginKey,TextSelection,EditorView,Decoration,DecorationSet,Fragment,baseKeymap,toggleMark,setBlockType,chainCommands,keymap,history,undo,redo,
  inputRules,textblockTypeInputRule,wrappingInputRule,wrapInList,splitListItem,liftListItem,sinkListItem,tableEditing,goToNextCell,gapCursor,dropCursor} from './vendor.js';
import {schema,blocksOf,partsIn,store,levelOf,newId,lettersOf,findWords,changes} from './document.js';
import {draw} from './figures.js';

const $=id=>document.getElementById(id),{nodes,marks}=schema;
const make=(tag,className,...inside)=>{const one=document.createElement(tag);if(className)one.className=className;one.append(...inside);return one;};
const button=(text,act,className='',title='')=>{const one=make('button',className,text);one.type='button';one.onclick=event=>{event.stopPropagation();act();};if(title){one.title=title;if(text.length===1)one.setAttribute('aria-label',title);}return one;};
let paper,view; // what the server last said, and the editor

// Every part keeps its stored text until somebody changes it here: reading Markdown and writing it again may change an empty line.
const stored=new Map(); // id -> {source, written}: the text as it was stored, and what `store` makes of just that
const documentOf=parts=>nodes.doc.create(null,parts.reduce((all,part)=>all.append(blocksOf(part)),Fragment.empty));
function remember(parts){for(const part of parts){const doc=documentOf([part]);stored.set(part.id,{source:part.text,written:store(doc,partsIn(doc)[0]).text});}}
function partsNow(){
  return partsIn(view.state.doc).map(part=>{
    const one=store(view.state.doc,part),was=stored.get(one.id);
    return was&&was.written===one.text?{...one,text:was.source}:one;
  });
}

// What is shown on top of the text: words with comments, plans, and what Claude changed since the author last sent something.
const shown=new PluginKey('shown');
const showing=new Plugin({key:shown,
  state:{init:()=>({places:new Map(),active:null}),
    apply(tr,old){
      const news=tr.getMeta(shown),places=news?.places||(tr.docChanged?new Map([...old.places].map(([id,{from,to}])=>[id,{from:tr.mapping.map(from,1),to:tr.mapping.map(to,-1)}])):old.places);
      return {places,active:news&&'active' in news?news.active:old.active};
    }},
  props:{decorations(state){
    const {places,active}=this.getState(state),all=[],doc=state.doc,parts=partsIn(doc);
    for(const [id,{from,to}] of places)if(from<to)all.push(Decoration.inline(from,to,{class:`about${id===active?' active':''}`,'data-thread':id}));
    parts.forEach((part,i)=>{
      const plan=part.heading.attrs.kind==='plan',old=paper.round>1&&paper.parts.find(one=>one.id===part.id),seen=old&&(old.seen?old.seen.text.split(/\n+/):[]);
      let written=!plan;for(let j=i+1;j<parts.length&&parts[j].heading.attrs.level>part.heading.attrs.level;j++)written||=parts[j].heading.attrs.kind!=='plan';
      doc.slice(part.from,part.to).content.forEach((node,at)=>{
        const from=part.from+at,heading=node.type===nodes.heading,names=[plan&&'plan',heading&&!written&&'unwritten',seen&&!heading&&old.text!==old.seen?.text&&!seen.some(line=>line.includes(node.textContent.slice(0,40)))&&'fresh'].filter(Boolean);
        const hint=!node.content.size&&(heading?'Title':node.type===nodes.figure?'What should this picture show?':'');
        if(hint)names.push('empty');
        if(names.length)all.push(Decoration.node(from,from+node.nodeSize,{class:names.join(' '),...(hint?{'data-hint':hint}:{})}));
      });
    });
    return DecorationSet.create(doc,all);
  }}});
/** Each heading has an id of its own: a new one gets one, and of two that are the same (copied and pasted) the second one does. */
const named=new Plugin({appendTransaction(steps,before,state){
  const seen=new Set(),{$from,$to,empty}=before.selection;let tr=null;
  // Whole parts that are cut or deleted take the line of their heading along.
  if(!empty&&steps.some(step=>step.docChanged&&!step.getMeta('remote')&&!step.getMeta('history$'))&&$from.parent.type===nodes.heading&&!$from.parentOffset&&!$from.sameParent($to)&&$to.parentOffset===$to.parent.content.size&&$from.before()>0){
    const at=$from.before(),left=state.doc.nodeAt(at);
    if(left?.type===nodes.heading&&!left.content.size&&left.attrs.id===$from.parent.attrs.id)return state.tr.delete(at,at+left.nodeSize);
  }
  state.doc.forEach((node,at)=>{
    if(node.type!==nodes.heading)return;
    if(!node.attrs.id||seen.has(node.attrs.id)){tr||=state.tr;const id=newId();tr.setNodeMarkup(at,null,{...node.attrs,id});seen.add(id);}else seen.add(node.attrs.id);
  });
  return tr;
}});
class FigureView{
  constructor(node){
    this.node=node;this.dom=make('figure');Object.assign(this.dom.dataset,{kind:node.attrs.kind,what:node.attrs.what});
    this.drawing=make('div','drawing');this.drawing.contentEditable='false';this.contentDOM=make('figcaption');this.dom.append(this.drawing,this.contentDOM);draw(this.dom);
  }
  update(node){if(node.type!==this.node.type||node.attrs.kind!==this.node.attrs.kind||node.attrs.what!==this.node.attrs.what)return false;this.node=node;return true;}
  stopEvent(event){return !!event.target.closest?.('canvas,button');}
  ignoreMutation(change){return change.type!=='selection'&&!this.contentDOM.contains(change.target);}
}

const heading=level=>(state,dispatch)=>{
  const {$from}=state.selection;
  if($from.depth&&$from.node(1).type===nodes.heading){dispatch?.(state.tr.setNodeMarkup($from.before(1),null,{...$from.node(1).attrs,level}));return true;}
  return setBlockType(nodes.heading,{level,id:null,kind:'plan'})(state,dispatch);
};
const asText=(state,dispatch)=>state.selection.$from.before(1)===0&&state.selection.$from.parent.type===nodes.heading?false:setBlockType(nodes.paragraph)(state,dispatch);
const picture=(state,dispatch)=>{
  const at=state.selection.$to.after(1),tr=state.tr.insert(at,nodes.figure.create({kind:'plan',what:'picture'}));
  dispatch?.(tr.setSelection(TextSelection.create(tr.doc,at+1)).scrollIntoView());return true;
};
const belowPicture=(state,dispatch)=>{ // Enter in a caption goes on below it
  const {$from}=state.selection;if($from.parent.type!==nodes.figure)return false;
  const at=$from.after(),tr=state.tr.insert(at,nodes.paragraph.create());dispatch?.(tr.setSelection(TextSelection.create(tr.doc,at+1)).scrollIntoView());return true;
};
const ACTS={bold:toggleMark(marks.strong),italic:toggleMark(marks.em),bullets:wrapInList(nodes.bullet_list),numbers:wrapInList(nodes.ordered_list),picture,undo,redo};
const act=command=>{command(view.state,view.dispatch,view);view.focus();};
const plugins=[
  inputRules({rules:[textblockTypeInputRule(/^(#{1,3})\s$/,nodes.heading,match=>({level:match[1].length,id:null,kind:'plan'})),wrappingInputRule(/^\s*[-*]\s$/,nodes.bullet_list),wrappingInputRule(/^(\d+)\.\s$/,nodes.ordered_list,match=>({order:+match[1]}))]}),
  keymap({'Mod-z':undo,'Mod-y':redo,'Shift-Mod-z':redo,'Mod-b':ACTS.bold,'Mod-i':ACTS.italic,'Mod-Alt-m':()=>{comment();return true;},
    Enter:chainCommands(belowPicture,splitListItem(nodes.list_item)),Tab:chainCommands(goToNextCell(1),sinkListItem(nodes.list_item)),'Shift-Tab':chainCommands(goToNextCell(-1),liftListItem(nodes.list_item))}),
  keymap(baseKeymap),history(),dropCursor({color:'#4acdbc',width:3}),gapCursor(),tableEditing(),named,showing,
];

// Saving, all by itself. `base` is what the server had when the text here was last the same.
let base=[],timer=0,busy=Promise.resolve(),dirty=false;
function status(text,error=false){$('status').textContent=text;$('status').classList.toggle('error',error);}
const plain=parts=>parts.map(({id,depth,title,text})=>({id,depth,title,text}));
const same=(a,b)=>a.depth===b.depth&&a.title===b.title&&a.text===b.text;
async function ask(op){
  const response=await fetch('/api/do',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(op)}),answer=await response.json();
  if(!response.ok){if(answer.parts)take(answer);throw Object.assign(Error(answer.error),{refused:true});}
  return answer;
}
/** Everything goes one after the other, and what was typed always goes first. Says whether it worked. */
function send(op){
  return busy=busy.then(async()=>{
    try{
      clearTimeout(timer);
      if(dirty){
        dirty=false;const sent=partsNow();
        try{take(await ask({do:'save',parts:sent,base,places:placesNow()}),sent);}catch(error){dirty=true;throw error;}
      }
      let answer=true;
      if(op){answer=await ask(op);take(answer);}
      status(paper.turn==='claude'?'Sent. Claude is reading, you can keep writing':'Saved');return answer;
    }catch(error){status(error.refused?error.message:'Not saved: the server is not running (python paper/paper.py). Your text stays here',true);if(dirty)timer=setTimeout(send,4000);return null;}
  });
}
function typed(){dirty=true;clearTimeout(timer);timer=setTimeout(send,700);if(!$('status').classList.contains('error'))status('Saving…');}
async function poll(){
  try{
    const {version}=await (await fetch('/api/version')).json();
    if(version!==paper.version)await (busy=busy.then(async()=>{if(!dirty)take(await (await fetch('/api/paper')).json(),base);}));
    if(!dirty&&$('status').classList.contains('error'))status('Saved');
  }catch{status('The server is not running (python paper/paper.py). Your text stays here',true);}
  setTimeout(poll,1500);
}
/** Takes over what the server says. `sent` is what the text here was when it was asked: parts that changed here since then stay as they are, and go to the server next. */
function take(next,sent=base){
  paper=next;
  const now=partsNow(),was=new Map(sent.map(part=>[part.id,part])),here=new Map(now.map(part=>[part.id,part]));
  const moved=JSON.stringify(now.map(part=>part.id))!==JSON.stringify(sent.map(part=>part.id));
  if(!moved){
    const target=next.parts.map(part=>{const mine=here.get(part.id);return mine&&was.has(part.id)&&!same(mine,was.get(part.id))?mine:part;});
    remember(next.parts.filter(part=>target.includes(part)));
    put(target);
    base=plain(next.parts.map((part,i)=>target[i]===part?part:was.get(part.id)));
  }else base=sent;
  places();outline();
}
/** Changes the document to these parts, but only where they differ, so that the cursor and the pictures stay. */
function put(parts){
  const doc=view.state.doc,found=partsIn(doc),kinds=new Map(paper.parts.map(part=>[part.id,part.kind]));let tr=view.state.tr;
  const now=new Map(partsNow().map(part=>[part.id,part]));
  if(found.length===parts.length&&found.every((part,i)=>part.id===parts[i].id)){
    for(let i=parts.length-1;i>=0;i--){
      const part=parts[i],{from,to,heading}=found[i],kind=kinds.get(part.id)||heading.attrs.kind;
      if(!same(now.get(part.id),part)){const news=nodes.doc.create(null,blocksOf({...part,kind})),old=nodes.doc.create(null,doc.slice(from,to).content),start=old.content.findDiffStart(news.content),end=old.content.findDiffEnd(news.content);
        if(start!==null){const less=Math.max(0,start-Math.min(end.a,end.b));tr.replace(from+start,from+end.a+less,news.slice(start,end.b+less));}}
      else if(heading.attrs.kind!==kind)tr.setNodeMarkup(from,null,{...heading.attrs,kind});
    }
  }else tr.replaceWith(0,doc.content.size,documentOf(parts.map(part=>({...part,kind:kinds.get(part.id)||'plan'}))).content);
  if(tr.docChanged)view.dispatch(tr.setMeta('addToHistory',false).setMeta('remote',true));
}

// Comments.
const drafts=new Map(); // what is being typed, by the thread that it answers, or `rewrite T3 0`; a new comment is `new`
let fresh=null; // a comment that is not sent yet: {node, quote, from, to}
const state=()=>shown.getState(view.state),threads=()=>paper.talk.filter(thread=>thread.open);
/** Finds the words of comments that are not in the text yet, or whose place is lost. */
function places(){
  const now=state().places,next=new Map(),parts=partsIn(view.state.doc);
  for(const thread of threads()){
    const old=now.get(thread.id),part=parts.find(one=>one.id===thread.node);
    if(old&&old.from<old.to)next.set(thread.id,old);
    else{const found=part&&findWords(view.state.doc,part,thread.quote);if(found)next.set(thread.id,found);}
  }
  if(fresh)next.set('new',now.get('new')||fresh);
  view.dispatch(view.state.tr.setMeta(shown,{places:next}).setMeta('addToHistory',false));
  cards();
}
function placesNow(){
  const all={},parts=partsIn(view.state.doc);
  for(const [id,{from,to}] of state().places){
    const part=parts.find(one=>from>=one.from&&from<one.to);
    if(id!=='new'&&part&&from<to)all[id]={node:part.id,quote:lettersOf(view.state.doc,from,to).text};
  }
  return all;
}
const LABEL={question:'Claude asks',pushback:'Claude disagrees',check:'Claude is not sure',suggest:'Claude suggests',comment:'You'};
function cards(){
  const typing=document.activeElement.closest?.('#comments')&&document.activeElement.dataset.key,at=typing&&[document.activeElement.selectionStart,document.activeElement.selectionEnd];
  const all=threads().filter(thread=>partsIn(view.state.doc).some(part=>part.id===thread.node)).map(card);
  if(fresh)all.push(card({id:'new',fresh:true,kind:'comment',replies:[]}));
  $('comments').replaceChildren(...all);
  if(typing){const field=$('comments').querySelector(`[data-key="${typing}"]`);field?.focus({preventScroll:true});field?.setSelectionRange(...at);}
  arrange();
}
function card(thread){
  const {active}=state(),one=make('section',`card${thread.id===active?' active':''}${thread.waits==='author'?' asks':''}`);one.dataset.thread=thread.id;
  one.onpointerdown=()=>{if(state().active!==thread.id)activate(thread.id);};
  if(thread.fresh){one.append(writer('new','Comment',async text=>{const {node,quote}=fresh,made=await send({do:'comment',node,quote,text});if(made){fresh=null;places();activate(made.made);}return made;},()=>{fresh=null;places();activate(null);}));return one;}
  const head=(label,text,by,number)=>{
    const key=`rewrite ${thread.id} ${number}`,mine=by==='author',top=make('header','',make('b','',label)),box=make('div',number===null?'':'reply',top);
    if(mine&&!drafts.has(key))top.append(button('Edit',()=>{drafts.set(key,text);cards();focus(key);},'icon'),button('Delete',()=>send({do:'erase',thread:thread.id,reply:number}),'icon'));
    if(number===null)top.append(button('✓',()=>send({do:'resolve',thread:thread.id}).then(done=>{if(done)undoable(thread.id);}),'icon','Resolve: hide this thread'));
    box.append(drafts.has(key)?writer(key,'',said=>send({do:'rewrite',thread:thread.id,reply:number,text:said}),()=>{}):make('p','',text));
    return box;
  };
  one.append(head(LABEL[thread.kind],thread.text,thread.by,null));
  if(thread.kind==='suggest'){
    const part=paper.parts.find(part=>part.id===thread.node),diff=make('p','diff');
    for(const [sign,words] of changes(`${part.title}\n${part.text}`,`${thread.title}\n${thread.new}`))diff.append(sign===' '?words:make(sign==='-'?'del':'ins','',words));
    one.append(diff,make('div','buttons',button('Accept',()=>send({do:'accept',thread:thread.id}),'main'),button('Reject',()=>send({do:'resolve',thread:thread.id}))));
  }
  if(thread.guess)one.append(make('p','guess',`Claude's guess: ${thread.guess}`));
  thread.replies.forEach((reply,i)=>one.append(head(reply.by==='claude'?'Claude':'You',reply.text,reply.by,i)));
  if(thread.id===active||thread.waits==='author'||drafts.has(thread.id))one.append(writer(thread.id,'Reply',text=>send({do:'reply',thread:thread.id,text}),()=>{}));
  return one;
}
/** A field with buttons as soon as there is something in it. What is typed stays until it is sent or cancelled. */
function writer(key,hint,sendIt,left){
  const field=make('textarea'),buttons=make('div','buttons'),box=make('div','',field,buttons);
  field.rows=1;field.placeholder=hint;field.value=drafts.get(key)||'';field.dataset.key=key;field.setAttribute('aria-label',hint||'Comment');
  const leave=()=>{drafts.delete(key);left();cards();},done=async()=>{if(field.value.trim()&&await sendIt(field.value)){drafts.delete(key);cards();}};
  const always=key==='new'||key.startsWith('rewrite'),tell=()=>{buttons.hidden=!always&&!field.value;arrange();};
  buttons.append(button(key.startsWith('rewrite')?'Save':hint,done,'main','Ctrl+Enter'),button('Cancel',leave,'','Esc'));
  field.oninput=()=>{field.value?drafts.set(key,field.value):drafts.has(key)&&drafts.set(key,'');tell();};
  field.onkeydown=event=>{if(event.key==='Escape')leave();if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)){event.preventDefault();done();}};
  buttons.hidden=!always&&!field.value;
  return box;
}
const focus=key=>$('comments').querySelector(`[data-key="${key}"]`)?.focus({preventScroll:true});
function undoable(id){const link=button('Undo',()=>send({do:'reopen',thread:id}));status('Resolved. ');$('status').append(link);}
function activate(id){
  if(state().active!==id)view.dispatch(view.state.tr.setMeta(shown,{active:id}).setMeta('addToHistory',false));
  for(const one of $('comments').children)one.classList.toggle('active',one.dataset.thread===id);
  if(id&&!$('comments').querySelector(`[data-key="${id}"]`))cards();else arrange();
}
/** Every card stands beside its words. If they are too close, the chosen one keeps its place and the others make room. */
function arrange(){
  if(innerWidth<=700)return;
  const top=$('comments').getBoundingClientRect().top,parts=partsIn(view.state.doc),{places,active}=state(),found=[];
  for(const one of $('comments').children){
    const id=one.dataset.thread,place=places.get(id),thread=paper.talk.find(thread=>thread.id===id),part=parts.find(part=>part.id===thread?.node),at=place&&place.from<place.to?place.from:part?part.from+1:fresh?.from||1;
    found.push({one,at,y:view.coordsAtPos(Math.min(at,view.state.doc.content.size)).top-top});
  }
  found.sort((a,b)=>a.at-b.at||a.one.dataset.thread.localeCompare(b.one.dataset.thread,'en',{numeric:true}));
  const middle=Math.max(0,found.findIndex(({one})=>one.dataset.thread===active)),height=i=>found[i].one.offsetHeight+8;
  for(let i=middle+1;i<found.length;i++)found[i].y=Math.max(found[i].y,found[i-1].y+height(i-1));
  for(let i=middle-1;i>=0;i--)found[i].y=Math.min(found[i].y,found[i+1].y-height(i));
  for(const {one,y} of found)one.style.top=`${y}px`;
}
/** Starts a comment on the chosen words, or on the paragraph with the cursor. */
function comment(){
  let {from,to,$from}=view.state.selection;
  if(from===to){from=$from.start();to=$from.end();}
  const {text,at}=lettersOf(view.state.doc,from,to),skip=text.length-text.trimStart().length,quote=text.trim(),part=partsIn(view.state.doc).findLast(part=>part.from<=from);
  fresh=quote?{node:part.id,quote,from:at[skip],to:at[skip+quote.length-1]+1}:{node:part.id,quote:'',from,to:from};
  $('add-comment').hidden=true;places();activate('new');focus('new');
}
function offer(){ // the button beside chosen words
  const {from,to,empty}=view.state.selection,show=!empty&&!!lettersOf(view.state.doc,from,to).text.trim()&&!document.body.classList.contains('selecting');
  $('add-comment').hidden=!show;if(!show)return;
  const sheet=$('sheet').getBoundingClientRect(),text=$('paper').getBoundingClientRect();
  $('add-comment').style.left=`${Math.min(text.right,sheet.right-90)-sheet.left-8}px`;$('add-comment').style.top=`${view.coordsAtPos(from).top-sheet.top}px`;
}

// The outline, and moving parts with everything below them.
let here='';
function outline(){
  const counts=new Map();for(const thread of threads())if(thread.waits==='author')counts.set(thread.node,(counts.get(thread.node)||0)+1);
  let chapter=0;
  $('outline').replaceChildren(...partsIn(view.state.doc).map(({id,heading})=>{
    const top=heading.attrs.level===1,link=make('a',top?'top':'',make('span','',(top?`${++chapter}. `:'')+(heading.textContent||'Title')));
    if(counts.has(id)){const count=make('span','count',String(counts.get(id)));count.title='Questions for you';link.append(count);}
    link.href=`#${id}`;link.dataset.id=id;link.draggable=true;link.style.setProperty('--depth',heading.attrs.level-1);
    link.onclick=event=>{event.preventDefault();go(id);};
    link.ondragstart=event=>lift(event,id);
    return link;
  }));
  where();
}
function go(id){const part=partsIn(view.state.doc).find(part=>part.id===id);if(part)scrollTo({top:view.nodeDOM(part.from).getBoundingClientRect().top+scrollY-70,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}
function where(){
  let found='';for(const part of partsIn(view.state.doc)){if(view.nodeDOM(part.from)?.getBoundingClientRect().top<140)found=part.id;else break;}
  for(const link of $('outline').children)link.classList.toggle('here',link.dataset.id===found);
  if(found!==here){here=found;$('outline').querySelector('.here')?.scrollIntoView({block:'nearest'});}
}
let lifted=null,target=null;
/** A part and all that is below it. */
function branch(id){const parts=partsIn(view.state.doc),i=parts.findIndex(part=>part.id===id);let j=i+1;while(j<parts.length&&parts[j].heading.attrs.level>parts[i].heading.attrs.level)j++;return {parts,i,j,from:parts[i].from,to:parts[j-1].to,level:parts[i].heading.attrs.level};}
function lift(event,id){lifted=id;event.dataTransfer.effectAllowed='move';event.dataTransfer.setData('application/x-part',id);$('outline').querySelector(`[data-id="${id}"]`)?.classList.add('moving');event.stopPropagation();}
/** Where it can go: before any part of its own level or a higher one, or at the end. A section never comes before the first chapter. */
function gaps(){
  const {parts,i,j,level}=branch(lifted),all=[];
  for(let k=0;k<=parts.length;k++)if((k===parts.length||parts[k].heading.attrs.level<=level)&&(k>0||level===1)&&!(k>i&&k<j))all.push({k,at:k<parts.length?parts[k].from:view.state.doc.content.size});
  return all;
}
function drag(event,yOf,show){
  if(!lifted)return;
  event.preventDefault();event.stopPropagation();event.dataTransfer.dropEffect='move';
  const best=gaps().map(gap=>({...gap,y:yOf(gap)})).reduce((a,b)=>Math.abs(a.y-event.clientY)<=Math.abs(b.y-event.clientY)?a:b);
  target=best.at;show(best);
}
function drop(event){
  if(!lifted)return;event.preventDefault();event.stopPropagation();
  const {from,to}=branch(lifted);
  if(target!==null&&(target<from||target>to)){
    const doc=view.state.doc,{places}=state(),content=doc.slice(from,to).content,at=target>to?target-(to-from):target,tr=view.state.tr.delete(from,to).insert(at,content);
    // Comments go along with their words.
    const moved=new Map([...places].map(([id,place])=>[id,place.from>=from&&place.to<=to?{from:place.from-from+at,to:place.to-from+at}:{from:tr.mapping.map(place.from,1),to:tr.mapping.map(place.to,-1)}]));
    view.dispatch(tr.setMeta(shown,{places:moved}));
  }
  lay();
}
function lay(){lifted=target=null;$('drop').hidden=true;$('grip').hidden=true;for(const link of $('outline').children)link.classList.remove('moving','before','after');}
$('outline').addEventListener('dragover',event=>{
  const links=[...$('outline').children],yOf=({k})=>k<links.length?links[k].getBoundingClientRect().top:links.at(-1).getBoundingClientRect().bottom;
  drag(event,yOf,({k})=>links.forEach((link,i)=>{link.classList.toggle('before',i===k);link.classList.toggle('after',k===links.length&&i===k-1);}));
});
$('sheet').addEventListener('dragover',event=>drag(event,({at})=>at<view.state.doc.content.size?view.nodeDOM(at).getBoundingClientRect().top-16:view.dom.lastElementChild.getBoundingClientRect().bottom,({y})=>{
  const sheet=$('sheet').getBoundingClientRect(),text=$('paper').getBoundingClientRect();Object.assign($('drop').style,{left:`${text.left-sheet.left}px`,width:`${text.width}px`,top:`${y-sheet.top}px`});$('drop').hidden=false;
}),true);
for(const name of ['outline','sheet'])$(name).addEventListener('drop',drop,true);
addEventListener('dragend',lay);
$('grip').ondragstart=event=>{lift(event,$('grip').dataset.id);const dom=view.nodeDOM(partsIn(view.state.doc).find(part=>part.id===lifted).from);event.dataTransfer.setDragImage(dom,0,0);};
$('sheet').addEventListener('pointermove',event=>{ // the handle beside the heading that the mouse is at
  if(lifted||event.buttons)return;
  const part=partsIn(view.state.doc).find(part=>{const box=view.nodeDOM(part.from)?.getBoundingClientRect();return box&&event.clientY>=box.top-8&&event.clientY<=box.bottom+8;});
  $('grip').hidden=!part||event.clientX>$('paper').getBoundingClientRect().right;if(!part)return;
  const sheet=$('sheet').getBoundingClientRect(),box=view.nodeDOM(part.from).getBoundingClientRect();
  $('grip').dataset.id=part.id;$('grip').style.left=`${box.left-sheet.left-28}px`;$('grip').style.top=`${box.top-sheet.top+box.height/2-13}px`;
});

function toolbar(){
  const {$from,from,to,empty}=view.state.selection,block=$from.depth?$from.node(1):null,on=mark=>empty?!!mark.isInSet(view.state.storedMarks||$from.marks()):view.state.doc.rangeHasMark(from,to,mark);
  $('style').value=block?.type===nodes.heading?block.attrs.level:0;
  $('toolbar').querySelector('[data-act=bold]').setAttribute('aria-pressed',on(marks.strong));$('toolbar').querySelector('[data-act=italic]').setAttribute('aria-pressed',on(marks.em));
}
$('style').onchange=()=>act(+$('style').value?heading(+$('style').value):asText);
$('toolbar').addEventListener('mousedown',event=>{if(event.target.closest('button'))event.preventDefault();});
$('toolbar').addEventListener('click',event=>{const name=event.target.closest('[data-act]')?.dataset.act;if(name)act(ACTS[name]);});
$('add-comment').onmousedown=event=>event.preventDefault();$('add-comment').onclick=comment;
$('send').onclick=()=>send({do:'send'});
$('preview').onchange=()=>{document.body.classList.toggle('preview',$('preview').checked);view.setProps({editable:()=>!$('preview').checked});if(!$('preview').checked)arrange();};
addEventListener('beforeunload',event=>{if(dirty||[...drafts.values()].some(text=>text.trim()))event.preventDefault();});
addEventListener('scroll',where,{passive:true});
new ResizeObserver(()=>{if(view)arrange();}).observe($('paper'));

paper=await (await fetch('/api/paper')).json();
remember(paper.parts);base=plain(paper.parts);
view=new EditorView($('paper'),{
  state:EditorState.create({doc:documentOf(paper.parts),plugins}),
  nodeViews:{figure:node=>new FigureView(node)},
  attributes:{'aria-label':'The paper',spellcheck:'true'},
  dispatchTransaction(tr){
    const before=view.state;view.updateState(view.state.apply(tr));
    if(tr.docChanged&&!tr.getMeta('remote')){typed();outline();}
    if(tr.docChanged)arrange();
    if(tr.selectionSet||tr.docChanged){toolbar();offer();}
    if(tr.selectionSet&&!tr.docChanged&&view.state.selection.empty&&!before.selection.eq(view.state.selection)){ // the cursor in words with a comment shows that comment
      const at=view.state.selection.from,found=[...state().places].find(([,{from,to}])=>from<=at&&at<=to);
      if((found?.[0]||null)!==state().active&&!fresh)queueMicrotask(()=>activate(found?.[0]||null));
    }
  },
  handleDOMEvents:{pointerdown(){document.body.classList.add('selecting');return false;}},
});
addEventListener('pointerup',()=>{document.body.classList.remove('selecting');setTimeout(offer);});
places();outline();toolbar();status('Saved');poll();
document.fonts?.ready.then(arrange);
