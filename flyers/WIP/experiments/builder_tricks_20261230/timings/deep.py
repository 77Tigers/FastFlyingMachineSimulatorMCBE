"""Does a timing get lighter if the estimate also looks at unusual pistons when the usual ones work already? Needs a test build (DEEP=k: begin with kind k).
usage: python deep.py STEPS SEEDS FILE.t.."""
import sys,re,os,json,subprocess,statistics,time,collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'tools'); from next_step import level
X=os.path.abspath('target/release/gc-deep.exe'); O='flyers/WIP/experiments/builder_tricks_20261230/out/timings/'
steps,seeds,F=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3:]; T=time.time()
def estimate(head,d):
    t=time.time(); out=subprocess.run([X,'estimate'],input=head,capture_output=True,text=True,env={**os.environ,'DEEP':str(d)}).stdout
    a=json.loads(out); return a if a['timing'].get('words') else None,time.time()-t
def look(f):
    text=open(f).read(); w=re.findall(r'word (\d+)',text); L=[l for l in text.splitlines() if l.startswith(('arrow','dot'))]
    if any('dot' in l for l in L): return None
    head=f'graph {len(w)} {w[0].count("1")} {len(w[0])}\n'+''.join(l+'\n' for l in L); a={d:estimate(head,d) for d in (0,3,4)}
    return (f,len(w),a) if a[0][0] else None
def build(j):
    t,s=j; out=subprocess.run([X,'build','--timing',t,'--steps',str(steps),'--seed',str(s),'--builders','1'],capture_output=True,text=True).stdout
    m=re.search(r'loads \[([\d, ]+)\]',out); return level([int(x) for x in m[1].split(',')]) if m and '(0 problems)' in out else None
key=lambda a:(a['pl'],a['burden'])
with ThreadPoolExecutor(7) as p:
    G=[g for g in p.map(look,F) if g]; J=[]
    print(len(G),'graphs; seconds for an estimate, mean',{d:round(statistics.mean(g[2][d][1] for g in G),2) for d in (0,3,4)},'most',{d:round(max(g[2][d][1] for g in G),2) for d in (0,3,4)},flush=True)
    for f,n,a in G:
        for d in (0,3,4):
            if a[d][0] and (d==0 or a[d][0]['timing']['words']!=a[0][0]['timing']['words']):
                t=O+os.path.basename(f)[:-2]+f'_deep{d}.t'; open(t,'w',newline='\n').write(a[d][0]['timing']['text']); J.append((f,d,t))
    R=dict(zip([(f,d,s) for f,d,t in J for s in range(seeds)],p.map(build,[(t,s+1) for f,d,t in J for s in range(seeds)])))
D=collections.defaultdict(list)
for f,n,a in G:
    b={d:[R[f,d,s] for s in range(seeds) if R.get((f,d,s))] for d in (0,3,4)}
    for d in (3,4):
        if not b[d] or not b[0]: continue
        d1=statistics.mean(b[d])-statistics.mean(b[0]); e=[a[k][0] for k in (0,d)]; who='estimate says lighter' if key(e[1])<key(e[0]) else 'estimate says not lighter'
        D[d,who].append(d1); print(os.path.basename(f)[:22],n,'segments, kind',d,'| estimate',*[f"{x['pl']} {x['burden']:.2f}" for x in e],f"| built {statistics.mean(b[0]):.2f} -> {statistics.mean(b[d]):.2f} ({d1:+.2f}) |",who[14:])
for k,v in sorted(D.items()): print(k,len(v),'graphs, change',round(statistics.mean(v),2),'lighter',sum(x<-.1 for x in v),'heavier',sum(x>.1 for x in v))
print(round(time.time()-T),'s')
