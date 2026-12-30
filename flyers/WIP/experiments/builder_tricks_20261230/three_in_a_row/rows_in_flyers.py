# Rows: a pusher right behind another pusher of the same segment, at the tick at which the one behind fires.
import sys,glob,random,json,subprocess,os,time,collections
from concurrent.futures import ThreadPoolExecutor
X=os.path.abspath('target/release/gc-tile3.exe'); E='flyers/WIP/experiments/builder_tricks_20261230/out/'; T=time.time()
def go(f):
    try: d=json.loads(subprocess.run([X,'world',f],capture_output=True,text=True,timeout=15).stdout)
    except Exception: return f,None,0
    P=[(p['victim'],tuple(a[:2]),a[2]+r['x'],r['moves'],[s[0]%d['c'] for s in r['shots']],q) for q,(p,a) in enumerate(zip(d['pistons'],d['at'])) if not p['sticky'] for r in p['roles'] if r['shots']]
    pos=lambda p,t: p[2]+sum(m<t for m in p[3])
    pair=collections.defaultdict(set)
    for a in P:
        for b in P:
            if a[5]!=b[5] and a[:2]==b[:2] and any(pos(b,t)-pos(a,t)==1 for t in a[4]): pair[a[5]].add(b[5])
    longest=lambda q,seen=(): 1+max([longest(n,seen+(q,)) for n in pair.get(q,()) if n not in seen+(q,)] or [0])
    return f,len(d['at']),max([longest(q) for q in list(pair)] or [1])
G={}
for d in sys.argv[1:]: G[d]=glob.glob((d if '/' in d else E+d)+'/**/*.flyer',recursive=True)
random.seed(1)
for n,F in G.items():
    if n!='bank': random.shuffle(F); F=F[:60]
    with ThreadPoolExecutor(3) as p: R=[r for r in p.map(go,F)]
    ok=[r for r in R if r[1]]; hit=[r for r in ok if r[2]>1]
    print(f'{n}: {len(ok)} of {len(F)} read, {len(hit)} with a row, lengths {dict(collections.Counter(r[2] for r in hit))}, {time.time()-T:.0f} s',flush=True)
    for r in sorted(hit,key=lambda r:-r[2])[:6]: print('    ',os.path.relpath(r[0],'flyers')[-80:],r[2])
