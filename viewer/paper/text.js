// Text of the paper: Markdown to HTML, and what changed between two versions. No page needed, so it can be tested.

export const escape=text=>text.replace(/[&<>"]/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[char]);

const safeLink=url=>/^(https?:\/\/|\.{0,2}\/|#)/.test(url);
function inline(text){
  const kept=[],keep=html=>`\u0000${kept.push(html)-1}\u0000`;
  return escape(text.replace(/\u0000/g,''))
    .replace(/`([^`]+)`/g,(_,code)=>keep(`<code>${code}</code>`))
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,(all,label,url)=>safeLink(url)?keep(`<a href="${url}">`)+label+keep('</a>'):all)
    .replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>')
    .replace(/(^|[^\w*])\*([^*\s](?:[^*]*[^*\s])?)\*(?!\w)/g,'$1<em>$2</em>')
    .replace(/\u0000(\d+)\u0000/g,(_,i)=>kept[i]);
}
const cells=line=>line.trim().replace(/^\||\|$/g,'').split('|').map(cell=>inline(cell.trim()));

/** `::kind what | caption` */
export function figureOf(line){
  const match=/^::(\w+)\s*([^|]*)(?:\|(.*))?$/.exec(line.trim());
  return match&&{kind:match[1],what:match[2].trim(),caption:(match[3]||'').trim()};
}
/** Figures become an empty <figure data-kind data-what>, which figures.js fills. */
export function toHtml(text){
  const out=[],lines=text.replace(/\r/g,'').split('\n');
  for(let i=0;i<lines.length;){
    const line=lines[i],figure=figureOf(line);
    const block=test=>{const from=i;while(i<lines.length&&test(lines[i]))i++;return lines.slice(from,i);};
    let match;
    if(!line.trim())i++;
    else if(line.startsWith('```')){i++;const code=block(one=>!one.startsWith('```'));i++;out.push(`<pre><code>${escape(code.join('\n'))}</code></pre>`);}
    else if(figure){i++;out.push(`<figure data-kind="${figure.kind}" data-what="${escape(figure.what)}"><div class="drawing"></div>${figure.caption?`<figcaption>${inline(figure.caption)}</figcaption>`:''}</figure>`);}
    else if((match=/^(#{3,5}) (.+)/.exec(line))){i++;out.push(`<h${match[1].length+1}>${inline(match[2])}</h${match[1].length+1}>`);}
    else if(/^\|/.test(line)){
      const rows=block(one=>/^\|/.test(one)),ruled=rows[1]&&/^[|\s:-]+$/.test(rows[1]);
      const row=(one,tag)=>`<tr>${cells(one).map(cell=>`<${tag}>${cell}</${tag}>`).join('')}</tr>`;
      out.push(`<div class="table"><table>${ruled?`<thead>${row(rows[0],'th')}</thead>`:''}<tbody>${rows.slice(ruled?2:0).map(one=>row(one,'td')).join('')}</tbody></table></div>`);
    }
    else if((match=/^\s*([-*]|\d+\.) /.exec(line))){
      const tag=/\d/.test(match[1])?'ol':'ul',item=/^\s*([-*]|\d+\.) /,items=[];
      for(const one of block(one=>item.test(one)||/^\s{2,}\S/.test(one)))item.test(one)?items.push(one.replace(item,'')):items[items.length-1]+=' '+one.trim();
      out.push(`<${tag}>${items.map(one=>`<li>${inline(one)}</li>`).join('')}</${tag}>`);
    }
    else out.push(`<p>${inline(block(one=>one.trim()&&!/^(```|::|#{3,5} |\||\s*([-*]|\d+\.) )/.test(one)).join(' ')||(i++,line))}</p>`);
  }
  return out.join('\n');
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
export const changesHtml=(before,after)=>changes(before,after).map(([sign,words])=>{
  const text=escape(words).replace(/\n/g,'<br>');
  return sign==='-'?`<del>${text}</del>`:sign==='+'?`<ins>${text}</ins>`:text;
}).join('');
