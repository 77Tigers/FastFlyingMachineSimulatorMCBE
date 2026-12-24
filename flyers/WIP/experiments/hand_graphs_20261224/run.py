"""Builds graphs that were written by hand. run.py EXE OUT SECONDS FILE..   The format is explained in batch1.txt. Short builds first, the best ones get longer ones."""
import sys,re,subprocess,time,os,threading,concurrent.futures as cf
exe,out,secs,*files=sys.argv[1:]; os.makedirs(out,exist_ok=True); end=time.time()+float(secs)
base={'A':(0,1,2,3),'K':(0,1,2,4),'G':(0,1,3,4),'B':(0,1,2),'C':(0,1,3)}
def word(n):
    if set(n)<={'0','1'} and len(n)>4: return n
    slots=5 if n[0] in 'BC' else 6  # 3 bps: 3 moves in 10 ticks
    s={(k+int(n[1:]))%slots for k in base[n[0]]}; return ''.join('10' if k in s else '00' for k in range(slots))
G={}
for f in files:
    for l in open(f):
        l=l.split('#')[0].strip()
        if not l: continue
        name,ws,ar=[x.strip() for x in l.split(':')]; ws=[word(w) for w in ws.split()]; ar=[a.split() for a in ar.split('/')]
        # name*4: four copies in a round, and 2<p3 is segment 2 of the copy before, 2>p3 that of the next one
        if '*' in name:
            many=int(name.split('*')[1]); size=len(ws); name=name.replace('*','_x')
            ref=lambda x,c: re.sub(r'^(\d+)([<>]?)',lambda m: str(int(m[1])+size*((c+{'<':-1,'>':1,'':0}[m[2]])%many)),x)
            ar=[[ref(x,c) for x in a] for c in range(many) for a in ar]; ws=ws*many
        # 3p without a number: as often as the builder likes, then no arrow to this segment has one
        many=[[re.match(r'\d+[pl](\d?)',x)[1] for x in a] for a in ar]
        bad=[i for i,a in enumerate(many) if (any(a) and not all(a)) or (all(a) and sum(map(int,a))!=ws[i].count('1'))]
        if bad or len(ar)!=len(ws): print('TYPO',name,bad,len(ar),len(ws)); continue
        t=''.join(f'word {w}\n' for w in ws)
        for i,a in enumerate(ar):
            for x in a: s,k,m=re.match(r'(\d+)([pl])(\d?)',x).groups(); t+=f"arrow {i} {'push' if k=='p' else 'pull'} {s} {m}\n"
        assert name not in G,name
        G[name]=t; open(f'{out}/{name}.t','w').write(t)
best={}
def build(j):
    name,steps,seed=j
    if time.time()>end: return
    try: o=subprocess.run([exe,'build','--timing',f'{out}/{name}.t','--steps',str(steps),'--seed',str(seed),'-o',f'{out}/{name}_{steps}_{seed}.flyer'],capture_output=True,text=True,timeout=max(5,end-time.time()+20)).stdout
    except subprocess.TimeoutExpired: return
    r=re.search(r'loads \[(.*?)\], (flies)?',o)
    if not r: best.setdefault(name,(99,99,o.strip()[:90])); return
    L=sorted(map(int,r[1].split(',')),reverse=True); e=(L[0],sum(1.6**(x-L[0]) for x in L),L,steps,seed,bool(r[2]))
    if e[:2]<best.get(name,(99,99))[:2]: best[name]=e
def rung(names,steps,seeds):
    with cf.ThreadPoolExecutor(3) as p: list(p.map(build,[(n,steps,s) for s in seeds for n in names]))
rank=lambda: [n for n in sorted(best,key=lambda n:best[n][:2]) if best[n][0]<99]
rung(list(G),int(os.environ.get("FIRST","20000")),[1]); print(int(end-time.time()),'s left after the short builds')
if os.environ.get("THEN"): rung(rank()[:6],int(os.environ["THEN"]),[2])
if not os.environ.get("SHORT"):
    rung(rank()[:len(G)//2],80000,[2]); rung(rank()[:12],400000,[3]); rung(rank()[:5],1500000,[4])
for n in rank(): print(n,*best[n][:1],best[n][2:])
for n in G:
    if best.get(n,(99,))[0]==99: print('--',n,best.get(n,('','','not reached'))[2])
