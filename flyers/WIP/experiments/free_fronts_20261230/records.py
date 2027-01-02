"""Only the back has to be light: builds of the graphs of flyers in which some segments may weigh RELIEF blocks more than the rest.
The free ones: every segment more than RING steps away from one with three partners or more. RING 0 leaves only the forks themselves, `none` frees nobody.
Needs the test build with the variables FREE and RELIEF (relief.diff beside this file).
usage: python records.py STEPS SEEDS RELIEF new|from FLYER.."""
import sys,re,os,subprocess,collections,time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'tools'); from next_step import level
X=os.path.abspath('target/release/gc-relief.exe'); O='flyers/WIP/experiments/free_fronts_20261230/out/records/'; os.makedirs(O,exist_ok=True)
steps,seeds,relief,how=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],sys.argv[4]
def run(*a,**env): return subprocess.run([X,*a],capture_output=True,text=True,stdin=subprocess.DEVNULL,env={**os.environ,**env}).stdout
def rings(n,arrows):
    near=collections.defaultdict(set)
    for v,s in arrows: near[v].add(s); near[s].add(v)
    dist={s:0 for s in range(n) if len(near[s])>=3}; todo=list(dist)
    for s in todo:
        for t in near[s]:
            if t not in dist: dist[t]=dist[s]+1; todo.append(t)
    return dist
def build(j):
    name,ring,free,s=j; out=f'{O}{name}_{how}_{ring}_{s}.flyer'
    text=run('build','--timing',f'{O}{name}.t','--steps',str(steps),'--seed',str(s),'--builders','1','-o',out,*(['--from',files[name]] if how=='from' else []),FREE=','.join(map(str,free)),RELIEF=relief)
    m=re.search(r'loads \[([\d, ]+)\]',text); return [int(x) for x in m[1].split(',')] if m and '(0 problems)' in text else None
files={os.path.basename(f)[:-6]:f for f in sys.argv[5:]}; jobs=[]; T=time.time()
for name,f in files.items():
    text='\n'.join(l for l in run('timing',f).splitlines() if not l.startswith('loads'))+'\n'; open(f'{O}{name}.t','w',newline='\n').write(text)
    n=text.count('word '); dist=rings(n,[(int(v),int(s)) for v,s in re.findall(r'arrow (\d+) \w+ (\d+)',text)])
    for ring in ('none',0,1,2):
        free=[] if ring=='none' else [s for s in range(n) if dist.get(s,99)>ring]
        jobs+=[(name,ring,tuple(free),s) for s in range(1,seeds+1)]
with ThreadPoolExecutor(int(os.environ.get('THREADS',11))) as p: got=dict(zip(jobs,p.map(build,jobs)))
for name,ring,free in dict.fromkeys(j[:3] for j in jobs):
    rows=[l for s in range(1,seeds+1) if (l:=got[name,ring,free,s])]; core=[s for s in range(len(rows[0]) if rows else 0) if s not in free]
    show=sorted(([l[s] for s in core],l) for l in rows); show.sort(key=lambda x:level(x[0]))
    print(f'{name:45} ring {ring!s:4} back of {len(core):2}: levels',[round(level(c),2) for c,_ in show],'| too many for PL13',[sum(max(0,x-13) for x in c) for c,_ in show],'| best',dict(zip(core,show[0][0])) if show else '','front',[show[0][1][s] for s in free] if show else '',flush=True)
print(f'{time.time()-T:.0f} s')
