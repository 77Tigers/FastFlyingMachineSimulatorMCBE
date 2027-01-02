"""The blocks of built flyers next to those of the estimate, per sort of segment (pushes + pulls / segments that pull it): real.py EXE LEVEL OUT..   OUT: folder with log.jsonl and flyers/; only flyers up to LEVEL."""
import sys,os,subprocess,json,collections,numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.append('../../../../tools'); import graphs,next_step
exe=os.path.abspath(sys.argv[1]); cap=float(sys.argv[2]); J=[]
for o in sys.argv[3:]:
    for r in graphs.rows_of(o+'/log.jsonl'):
        f=r.get('flyer') and f"{o}/flyers/{r['flyer']}"
        if r.get('loads') and f and os.path.exists(f) and next_step.level(r['loads'])<=cap: J.append((f,r))
def one(j):
    f,r=j; g,loads=graphs.look(exe,f); t=f'out/tmp_{os.path.basename(f)}.t'; open(t,'w').write(graphs.text(g))
    try: p=json.loads(subprocess.run([exe,'parts',t,f],capture_output=True,text=True).stdout.splitlines()[0])
    finally: os.remove(t)
    return g,loads,p,graphs.estimate(exe,g)
with ThreadPoolExecutor(6) as P: R=list(P.map(one,J))
D=collections.defaultdict(list)
for g,loads,p,s in R:
    if not s or 'text' not in s['timing']: continue
    for i in range(len(loads)):
        own=[(k,v) for k,v in g[1].items() if k[0]==i]; a=sum(v for k,v in own if k[1]=='push'); q=[v for k,v in own if k[1]=='pull']; e=s['parts'][i]
        near={k[2] for k,_ in own}|{k[0] for k in g[1] if k[2]==i}
        D[a,sum(q),len(q)].append([p[i][0],p[i][1],p[i][2],p[i][3],loads[i],e['glue'],e['redstone']+e['power'],e['pistons'],s['loads'][i],s['extra'][i],len(near),sum(v for k,v in g[1].items() if k[2]==i)])
print(len(R),'flyers; per sort: count | built: glue for pistons, other glue, power, pistons = load | said: glue, power, pistons = load | partners, moves it makes')
for k,v in sorted(D.items()):
    if len(v)>=8: m=np.mean(v,0); print(f'{k[0]}+{k[1]}/{k[2]} {len(v):4} | {m[0]:4.1f} {m[1]:4.1f} {m[2]:4.1f} {m[3]:4.1f} = {m[4]:4.1f} | {m[5]:4.1f} {m[6]:4.1f} {m[7]:4.1f} = {m[8]:4.1f} (long {m[9]:.1f}) | {m[10]:.1f} {m[11]:.1f}')
