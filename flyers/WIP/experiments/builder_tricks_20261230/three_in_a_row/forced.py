"""Does a flyer get lighter if one push has to come from the back piston of a row? Same graph, same rough start, same steps, with and without that rule.
usage: python forced.py KIND STEPS STARTS SEED MINUTES GRAPHS   KIND: whole (graphs as they are) or split (one segment pushed 4 times by one: now 2 and 2)
The program is a test build (ROW=segment:tick), see NOTES. Every build goes into out/row/log.jsonl."""
import sys,json,re,os,subprocess,random,time,collections,threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'tools'); sys.path.insert(0,'target/big/fly')
from next_step import level
X=os.path.abspath('target/release/gc-row.exe'); E='flyers/WIP/experiments/builder_tricks_20261230/out/'; O=E+'row/'
kind,steps,starts,seed0,minutes,graphs=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]),int(sys.argv[6])
rng=random.Random(seed0); T=time.time(); lock=threading.Lock()
def build(t,out,n,s,known=None,row=None):
    c=[X,'build','--timing',t,'--steps',str(n),'--seed',str(s),'--builders','1','-o',out]+(['--from',known] if known else [])
    env={**os.environ}; env.pop('ROW',None)
    if row: env['ROW']=f'{row[0]}:{row[1]}'
    try: said=subprocess.run(c,capture_output=True,text=True,env=env,timeout=900).stdout.split('\n')[0]
    except subprocess.TimeoutExpired: return None
    m=re.search(r'loads \[([\d, ]+)\]',said); return [int(x) for x in m[1].split(',')] if m and '(0 problems)' in said else None
best={}
for d in ('anew_3.33','night_3.33'):
    for l in open(E+d+'/log.jsonl'):
        r=json.loads(l)
        if r.get('loads') and r['size']<=26 and (r['graph'] not in best or level(r['loads'])<level(best[r['graph']]['loads'])): best[r['graph']]=r
G=sorted(best.values(),key=lambda r:level(r['loads']))[:graphs]
jobs=[]
for r in G:
    text=r['text'].strip()+'\n'; words=re.findall(r'word (\d+)',text); arrows=[(int(v),k,int(s),int(n)) for v,k,s,n in re.findall(r'arrow (\d+) (push|pull) (\d+) (\d+)',text)]
    name=r['graph']; pushes=lambda v,A: [(s,n) for w,k,s,n in A if w==v and k=='push']
    if kind=='split':
        # C may be anyone it already touches whose moves can bring the other two pistons home: 2, 3 or 4 slots later.
        near=lambda v:{a[2] for a in arrows if a[0]==v}|{a[0] for a in arrows if a[2]==v}
        lag=lambda v,c: next((k for k in range(6) if words[c]==words[v][-2*k:]+words[v][:-2*k]),0) if words[v].count('1')==4 else 0
        ways=[(v,s,c) for v,k,s,n in arrows if k=='push' and n==4 for c in range(len(words)) if c not in(v,s) and lag(v,c) in(2,3,4) and (near(v)|near(s))&{c}]
        if not ways: continue
        plain=O+f'{name}.t'; open(plain,'w',newline='\n').write(text)
        v,s,c=rng.choice(ways); arrows=[(a,k,b,2) if (a,k,b)==(v,'push',s) else (a,k,b,n) for a,k,b,n in arrows]+[(v,'push',c,2)]
        text=re.sub(r'arrow .*\n','',text)+''.join(f'arrow {a} {k} {b} {n}\n' for a,k,b,n in arrows); name+=f'_{v}_{c}'
    else: v=rng.choice([v for v in range(len(words)) if sum(n for s,n in pushes(v,arrows))>=2 ])
    t=O+f'{name}.t'; open(t,'w',newline='\n').write(text)
    jobs+=[(name,t,v,words[v],k,r['loads']) for k in range(1,starts+1)]
def one(j):
    name,t,v,word,k,old=j; f=lambda x: O+f'{name}_{v}_{k}_{x}.flyer'; out={'graph':name,'kind':kind,'segment':v,'seed':k,'steps':steps,'before':level(old)}
    if time.time()-T>60*minutes: return
    if kind=='split':  # the same graph without the split
        p=O+name.split('_')[0]+'.t'; a=build(p,f('plain0'),steps//6,k); out['plain']=build(p,f('plain'),steps,k,f('plain0')) if a else None
    first=build(t,f('start'),steps//6,k); out['start']=first
    if first:
        out['free']=build(t,f('free'),steps,k,f('start'))
        for i,tick in enumerate([m.start() for m in re.finditer('1',word)][:3]):
            out[f'row{i}']=build(t,f(f'row{i}'),steps,k,f('start'),(v,tick))
    out['seconds']=round(time.time()-T)
    with lock:
        with open(O+'log.jsonl','a') as h: h.write(json.dumps(out)+'\n')
        L=lambda x: '%.2f'%level(out[x]) if out.get(x) else '-'
        print(name[:20],v,k,'| not split',L('plain'),'| start',L('start'),'| free',L('free'),'| row, back fires 1st/2nd/3rd',L('row0'),L('row1'),L('row2'),'|',out['seconds'],'s',flush=True)
with ThreadPoolExecutor(9) as p: list(p.map(one,jobs))
