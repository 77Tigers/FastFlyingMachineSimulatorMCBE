// The paper as one document for the editor, and back to the parts that are stored: a heading with an id and the Markdown below it. No page needed.
import {Schema,Fragment,tableNodes,addListNodes,MarkdownParser,MarkdownSerializer,defaultMarkdownSerializer,markdownSchema,markdownIt} from './vendor.js';

const own={
  doc:{content:'heading block*'},
  heading:{attrs:{level:{default:2},id:{default:null},kind:{default:'plan'}},content:'inline*',marks:'',group:'block',defining:true,
    parseDOM:[1,2,3,4,5,6].map(level=>({tag:`h${level}`,getAttrs:dom=>({level:Math.min(3,level),id:dom.dataset.id||null,kind:dom.dataset.kind||'plan'})})),
    toDOM:node=>[`h${node.attrs.level}`,{'data-id':node.attrs.id,'data-kind':node.attrs.kind},0]},
  // A picture: what it shows is not edited here, its caption is.
  figure:{attrs:{kind:{default:'plan'},what:{default:''}},content:'text*',marks:'',group:'block',isolating:true,draggable:true,
    parseDOM:[{tag:'figure[data-kind]',contentElement:'figcaption',getAttrs:dom=>({kind:dom.dataset.kind,what:dom.dataset.what||''})}],
    toDOM:node=>['figure',{'data-kind':node.attrs.kind,'data-what':node.attrs.what},['figcaption',0]]},
};
const basic=markdownSchema.spec.nodes.remove('image').remove('blockquote').remove('horizontal_rule').remove('ordered_list').remove('bullet_list').remove('list_item');
export const schema=new Schema({
  nodes:addListNodes(basic.update('doc',own.doc).update('heading',own.heading).addToEnd('figure',own.figure).addToEnd('part',{content:'block*'}),'paragraph block*','block').append(tableNodes({tableGroup:'block',cellContent:'inline*',cellAttributes:{}})),
  marks:markdownSchema.spec.marks,
});

const markdown=markdownIt('commonmark',{html:false}).enable('table').disable(['heading','lheading','blockquote','hr','reference','image']);
markdown.block.ruler.before('fence','figure',(state,line,_,silent)=>{
  const match=/^::(\w+)\s*([^|]*)(?:\|(.*))?$/.exec(state.src.slice(state.bMarks[line]+state.tShift[line],state.eMarks[line]).trim());
  if(!match)return false;
  if(silent)return true;
  // `::plan kind: what it will show`: that description is what the writers edit, so it is the caption.
  let [,kind,what,caption='']=match;
  if(kind==='plan'){const parts=/^([^:]*):\s*(.*)$/.exec(what.trim())||['','picture',what.trim()];what=parts[1];caption=parts[2]+(caption?`| ${caption}`:'');}
  state.push('figure_open','figure',1).attrs=[['kind',kind],['what',what.trim()]];
  const inline=state.push('inline','',0);inline.content='';inline.children=[];inline.map=[line,line+1];
  const text=new state.Token('text','',0);text.content=caption.trim();inline.children.push(text);
  state.push('figure_close','figure',-1);
  state.line=line+1;return true;
},{alt:['paragraph']});
const none={ignore:true,noCloseToken:false};
const parser=new MarkdownParser(Object.create(schema,{topNodeType:{value:schema.nodes.part}}),markdown,{ // the text of one part has no heading
 
  paragraph:{block:'paragraph'},list_item:{block:'list_item'},bullet_list:{block:'bullet_list'},ordered_list:{block:'ordered_list',getAttrs:token=>({order:+token.attrGet('start')||1})},
  code_block:{block:'code_block',noCloseToken:true},fence:{block:'code_block',noCloseToken:true},hardbreak:{node:'hard_break'},
  figure:{block:'figure',getAttrs:token=>({kind:token.attrGet('kind'),what:token.attrGet('what')})},
  table:{block:'table'},thead:none,tbody:none,tr:{block:'table_row'},th:{block:'table_header'},td:{block:'table_cell'},
  em:{mark:'em'},strong:{mark:'strong'},link:{mark:'link',getAttrs:token=>({href:token.attrGet('href')})},code_inline:{mark:'code',noCloseToken:true},
});
const line=node=>node.textContent.replace(/\s+/g,' ').trim();
const serializer=new MarkdownSerializer({...defaultMarkdownSerializer.nodes,
  bullet_list(state,node){state.renderList(node,'  ',()=>'- ');},
  figure(state,node){
    const {kind,what}=node.attrs,caption=line(node);
    state.write(kind==='plan'?`::plan ${what}: ${caption}`:`::${kind} ${what}${caption?` | ${caption}`:''}`);state.closeBlock(node);
  },
  table(state,node){
    node.forEach((row,_,i)=>{
      state.write('|');row.forEach(cell=>{state.write(' ');state.renderInline(cell);state.write(' |');});state.ensureNewLine();
      if(!i){state.write('|'+'---|'.repeat(row.childCount));state.ensureNewLine();}
    });
    state.closeBlock(node);
  },
},defaultMarkdownSerializer.marks);

export const levelOf=depth=>Math.min(3,depth+1);
export const newId=()=>`own-${Math.random().toString(36).slice(2,8)}`;
/** The blocks of one stored part, its heading first. */
export function blocksOf(part){
  const title=part.title?schema.text(part.title):null;
  return Fragment.from(schema.nodes.heading.create({id:part.id,level:levelOf(part.depth),kind:part.kind},title)).append(part.text?parser.parse(part.text).content:Fragment.empty);
}
/** Where every part is in the document: {id, from, to, heading}. */
export function partsIn(doc){
  const found=[];
  doc.forEach((node,at)=>{
    if(node.type===schema.nodes.heading)found.push({id:node.attrs.id,from:at,to:at+node.nodeSize,heading:node});
    else if(found.length)found.at(-1).to=at+node.nodeSize;
  });
  return found;
}
export function store(doc,{from,to,heading}){
  const blocks=[];
  doc.slice(from,to).content.forEach(node=>{if(node.type!==schema.nodes.heading)blocks.push(node);});
  return {id:heading.attrs.id,depth:heading.attrs.level-1,title:line(heading),text:blocks.length?serializer.serialize(schema.nodes.part.create(null,blocks),{tightLists:true}).trim():''};
}

/** The text between two places, and where in the document each letter of it is. */
export function lettersOf(doc,from,to){
  let text='';const at=[];
  doc.nodesBetween(from,to,(node,pos)=>{
    if(node.isTextblock&&text){text+='\n';at.push(pos);}
    if(node.isText)for(let i=Math.max(0,from-pos);i<node.text.length&&pos+i<to;i++){text+=node.text[i];at.push(pos+i);}
  });
  return {text,at};
}
export function findWords(doc,part,words){
  const {text,at}=lettersOf(doc,part.from,part.to),i=words?text.indexOf(words):-1;
  return i<0?null:{from:at[i],to:at[i+words.length-1]+1};
}

/** What became of a text, as [sign, words] with sign ' ', '-' or '+': the longest words in common stay. */
export function changes(before,after){
  const split=text=>text.match(/\s+|[^\s]+/g)||[],a=split(before),b=split(after);
  const best=Array.from({length:a.length+1},()=>new Uint16Array(b.length+1));
  for(let i=a.length-1;i>=0;i--)for(let j=b.length-1;j>=0;j--)best[i][j]=a[i]===b[j]?best[i+1][j+1]+1:Math.max(best[i+1][j],best[i][j+1]);
  const out=[],say=(sign,word)=>{const last=out[out.length-1];if(last?.[0]===sign)last[1]+=word;else out.push([sign,word]);};
  let i=0,j=0;
  while(i<a.length||j<b.length){
    if(i<a.length&&j<b.length&&a[i]===b[j]){say(' ',a[i]);i++;j++;}
    else if(i<a.length&&(j>=b.length||best[i+1][j]>=best[i][j+1]))say('-',a[i++]);
    else say('+',b[j++]);
  }
  return out;
}
