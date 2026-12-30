"""What if power blocks weighed nothing (free_power.diff)? The loads without them, of flyers that a test build made from records. usage: python free_power.py STEPS SEEDS JOBS FLYER.."""
import sys,re,os,subprocess,json
from concurrent.futures import ThreadPoolExecutor
steps,seeds,jobs,files=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4:]; O='flyers/WIP/experiments/zoo_166_20261230/out/records/'
X=lambda e: os.path.abspath(f'target/release/{e}.exe'); name=lambda f: os.path.basename(f)[:-6]
def run(e,*a,**env): return subprocess.run([X(e),*a],stdin=subprocess.DEVNULL,capture_output=True,text=True,env={**os.environ,**env}).stdout
def bare(f):
    l=[int(x) for x in re.search(r'loads \[([\d, ]+)\]',run('graph-construct','timing',f))[1].split(',')]; p=[0]*len(l)
    for c in json.loads(run('graph-construct','world',f))['cells']: p[c[0]]+=c[1].split('(')[0] in ('Redstone','Rod','Observer')
    return l,p,[a-b for a,b in zip(l,p)]
def build(j):
    f,s=j; out=f'{O}{name(f)}_free_{s}.flyer'; run('gc-free','build','--from',f,'--timing',f'{O}{name(f)}.t','--steps',steps,'--seed',str(s),'--builders','1','-o',out,FREEPOWER='1'); return bare(out)
J=[(f,s) for f in files for s in range(1,seeds+1)]
with ThreadPoolExecutor(jobs) as p: got=dict(zip(J,p.map(build,J)))
for f in files:
    l,p,b=bare(f); print(name(f),'\n  record: without power',sorted(b)[::-1][:12],'power blocks',sum(p))
    for s in range(1,seeds+1): l,p,b=got[f,s]; print('  free power:',sorted(b)[::-1][:12],'power blocks',sum(p),'real loads',sorted(l)[::-1][:6],flush=True)
