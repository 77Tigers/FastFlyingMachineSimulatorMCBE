"""Timings of a record's graph that are far from its own: walks through the timings that work, one to three segments at a time, that prefer a low burden.
The best ones that differ from each other get a short build, the best three of those and the flyer's own timing get long builds with new seeds.
usage: python far.py ROUNDS SHORT LONG SEEDS FLYER.."""
import sys,re,os,json,random,subprocess,statistics,time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'tools'); from next_step import level
X=os.path.abspath('target/release/gc-tile3.exe'); O='flyers/WIP/experiments/builder_tricks_20261230/out/timings/far/'; os.makedirs(O,exist_ok=True)
rounds,short,long,seeds=map(int,sys.argv[1:5]); WALKS=2
def ask(head,sets):
    t=''.join(f'{head}words {" ".join(w)}\nend\n' for w in sets)
    return [json.loads(l) for l in subprocess.run([X,'estimate','--many'],input=t,capture_output=True,text=True).stdout.splitlines()]
def build(j):
    t,steps,s=j; out=subprocess.run([X,'build','--timing',t,'--steps',str(steps),'--seed',str(s),'--builders','1','-o',f'{t[:-2]}_{s}.flyer'],capture_output=True,text=True).stdout
    m=re.search(r'loads \[([\d, ]+)\]',out); return level([int(x) for x in m[1].split(',')]) if m and '(0 problems)' in out else None
def apart(a,b):
    """Segments with other moves, whenever the cycle starts."""
    c=len(a[0]); return min(sum(x!=y[k:]+y[:k] for x,y in zip(a,b)) for k in range(0,c,2))
def walk(j):
    f,seed=j; name=os.path.basename(f)[:-6]; text=subprocess.run([X,'timing',f],capture_output=True,text=True).stdout
    own=tuple(re.findall(r'word (\d+)',text)); n,c,m=len(own),len(own[0]),own[0].count('1'); rng=random.Random(seed)
    head=f'graph {n} {m} {c}\n'+''.join(l+'\n' for l in text.splitlines() if l.startswith(('arrow','dot')))
    pool=sorted({w[-2*k:]+w[:-2*k] for w in own for k in range(c//2)}); seen={}; now=own; tried=0
    for r in range(rounds):
        sets=set()
        while len(sets)<60:
            w=list(now)
            for s in rng.sample(range(n),rng.choice([1,1,1,2,2,3])): w[s]=rng.choice(pool)
            if tuple(w) not in seen: sets.add(tuple(w))
        sets=sorted(sets); tried+=len(sets)
        ok=[(a['burden'],w,a['timing']['text']) for w,a in zip(sets,ask(head,sets)) if a and a['timing'].get('words')]
        for b,w,t in ok: seen[w]=(b,t)
        # Further from the start on the way out, then lighter.
        if ok: now=min(ok,key=lambda x:x[0]-(.3*apart(own,x[1]) if r<rounds/2 else 0)+rng.random()*.3)[1]
    first=ask(head,[own])[0]
    return name,own,first['burden'] if first and first['timing'].get('words') else None,first['timing']['text'],tried,seen
T=time.time()
with ThreadPoolExecutor(11) as p:
    G={}
    for name,own,b,text,tried,seen in p.map(walk,[(f,s) for f in sys.argv[5:] for s in range(WALKS)]):
        g=G.setdefault(name,[own,b,text,0,{}]); g[3]+=tried; g[4].update(seen)
    files={}
    for name,(own,b,text,tried,seen) in G.items():
        keep=[]
        for w in sorted(seen,key=lambda w:seen[w][0]):
            if apart(own,w)>=3 and all(apart(w,k)>=3 for k in keep): keep.append(w)
            if len(keep)==10: break
        fs=files[name]=[(O+name+'_own.t',b,0)]; open(fs[0][0],'w',newline='\n').write(text)
        for k,w in enumerate(keep): f=f'{O}{name}_{k}.t'; open(f,'w',newline='\n').write(seen[w][1]); fs.append((f,seen[w][0],apart(own,w)))
        print(name,len(own),'segments:',len(seen),'of',tried,'work, furthest',max((apart(own,w) for w in seen),default=0),'| own burden',b,'| others',[(round(x[1],2),x[2]) for x in fs[1:]],f'{time.time()-T:.0f} s',flush=True)
    jobs=[(f[0],short,s) for fs in files.values() for f in fs for s in (1,2)]; got=dict(zip(jobs,p.map(build,jobs)))
    pick={}
    for name,fs in files.items():
        first=lambda f:min(got[f[0],short,s] or 99 for s in (1,2)); print(name,'short builds: own',first(fs[0]),'others',[round(first(f),2) for f in fs[1:]],f'{time.time()-T:.0f} s',flush=True)
        pick[name]=[fs[0]]+sorted(fs[1:],key=first)[:3]
    jobs=[(f[0],long,s) for s in range(11,11+seeds) for fs in pick.values() for f in fs]; got=dict(zip(jobs,p.map(build,jobs)))
    for name,fs in pick.items():
        for f in fs:
            v=[got[f[0],long,s] for s in range(11,11+seeds) if got[f[0],long,s]]
            if v: print(name,os.path.basename(f[0]),f'{f[2]:2} segments differ, burden {f[1]:.2f}: {statistics.mean(v):.2f}, best {min(v):.2f} ({len(v)} builds)',flush=True)
