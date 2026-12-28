// Does the picture stay where it is when X switches between edit and view in full screen? node fullscreen.mjs DIST  (Edge without a window)
import {spawn} from 'node:child_process';import {createServer} from 'node:http';import {readFile,mkdtemp} from 'node:fs/promises';import {tmpdir} from 'node:os';import {join,extname} from 'node:path';
const dist=process.argv[2],types={'.js':'text/javascript','.mjs':'text/javascript','.html':'text/html','.css':'text/css','.wasm':'application/wasm','.json':'application/json'};
const server=createServer(async(q,s)=>{const p=decodeURIComponent(new URL(q.url,'http://x').pathname);try{const b=await readFile(join(dist,p==='/'?'index.html':p));s.setHeader('content-type',types[extname(p==='/'?'index.html':p)]||'application/octet-stream');s.end(b);}catch{s.statusCode=404;s.end();}}).listen(0,'127.0.0.1');
await new Promise(r=>server.once('listening',r));const url=`http://127.0.0.1:${server.address().port}/`;
const edge=spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--headless=new','--remote-debugging-port=9333','--window-size=1200,800',`--user-data-dir=${await mkdtemp(join(tmpdir(),'edge'))}`,url],{stdio:'ignore'});
const wait=ms=>new Promise(r=>setTimeout(r,ms));let page;for(let i=0;i<40&&!page;i++){await wait(500);page=await fetch('http://127.0.0.1:9333/json').then(r=>r.json()).then(l=>l.find(t=>t.type==='page'&&t.url===url)).catch(()=>0);}
const ws=new WebSocket(page.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let id=0;const open=new Map();ws.onmessage=m=>{const d=JSON.parse(m.data);open.get(d.id)?.(d);};
const send=(method,params={})=>new Promise(r=>{open.set(++id,r);ws.send(JSON.stringify({id,method,params}));});
const run=async expression=>(await send('Runtime.evaluate',{expression,awaitPromise:true,userGesture:true,returnByValue:true})).result?.result?.value;
const x=async()=>{for(const type of ['keyDown','keyUp'])await send('Input.dispatchKeyEvent',{type,key:'x',code:'KeyX',windowsVirtualKeyCode:88});await wait(600);};
const see=()=>run(`JSON.stringify({full:document.fullscreenElement?.id,editing:document.querySelector('#viewport').classList.contains('editing'),canvas:(r=>[r.x,r.y,r.width,r.height])(document.querySelector('#canvas canvas').getBoundingClientRect()),bar:(r=>[r.y,r.height])(document.querySelector('.strip').getBoundingClientRect()),screen:innerHeight})`);
await wait(3000);await run(`document.querySelector('#fullscreen').click()`);await wait(1000);
for(let i=0;i<3;i++){console.log(await see());if(i<2)await x();}
const {writeFile}=await import('node:fs/promises');await run(`document.querySelector('#viewport').classList.contains('editing')`)||await x();await writeFile(process.argv[3],Buffer.from((await send('Page.captureScreenshot')).result.data,'base64'));
await send('Browser.close');server.close();process.exit(0);
