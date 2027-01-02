"""Goes on from flyers with several builders and says how many blocks are too many for the next push limit. usage: python records.py STEPS SEEDS JOBS EXE,EXE FLYER.."""
import sys,re,os,subprocess
from concurrent.futures import ThreadPoolExecutor
steps,seeds,jobs,exes,files=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4].split(','),sys.argv[5:]
O='flyers/WIP/experiments/zoo_166_20261230/out/records/'; os.makedirs(O,exist_ok=True); X=lambda e: os.path.abspath(f'target/release/{e}.exe')
def run(e,*a): return subprocess.run([X(e),*a],stdin=subprocess.DEVNULL,capture_output=True,text=True).stdout
name=lambda f: os.path.basename(f)[:-6]
def loads(text): m=re.search(r'loads \[([\d, ]+)\]',text); return m and [int(x) for x in m[1].split(',')]
goal={}
for f in files:
    text=run('graph-construct','timing',f); goal[f]=max(loads(text))-1; open(f'{O}{name(f)}.t','w',newline='\n').write('\n'.join(l for l in text.splitlines() if not l.startswith('loads'))+'\n'); print(name(f),'starts with',sum(max(0,x-goal[f]) for x in loads(text)),'too many for PL',goal[f],flush=True)
def build(j):
    f,e,s=j; text=run(e,'build','--from',f,'--timing',f'{O}{name(f)}.t','--steps',steps,'--seed',str(s),'--builders','1','-o',f'{O}{name(f)}_{e}_{steps}_{s}.flyer'); l=loads(text)
    return sum(max(0,x-goal[f]) for x in l) if l and '(0 problems)' in text else None
J=[(f,e,s) for f in files for s in range(1,seeds+1) for e in exes]
with ThreadPoolExecutor(jobs) as p: got=dict(zip(J,p.map(build,J)))
for f in files: print(name(f),*[f'| {e} '+str(sorted((got[f,e,s] for s in range(1,seeds+1)),key=lambda x: 99 if x is None else x)) for e in exes],flush=True)
