"""Variants of the test build (knobs.diff: KNOBS=G0,G1,NOISE,PRESS,HEAT, empty is the usual) on the same timings and seeds.
VAR names another variable than KNOBS.
usage: python knobs.py STEPS SEEDS JOBS KNOBS/KNOBS.. TIMING.t.."""
import sys,re,os,subprocess,statistics,time,collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'tools'); from next_step import level
steps,seeds,jobs,knobs,files=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4].split('/'),sys.argv[5:]
X=os.path.abspath(os.environ.get('EXE','target/release/gc-knobs.exe'))
def build(j):
    k,f,s=j; t=time.time()
    out=subprocess.run([X,'build','--timing',f,'--steps',steps,'--seed',str(s),'--builders','1'],capture_output=True,text=True,env={**os.environ,os.environ.get('VAR','KNOBS'):k},stdin=subprocess.DEVNULL).stdout
    m=re.search(r'loads \[([\d, ]+)\]',out); return (level([int(v) for v in m[1].split(',')]) if m and '(0 problems)' in out else None),time.time()-t
J=[(k,f,s) for f in files for s in range(1,seeds+1) for k in knobs]
with ThreadPoolExecutor(jobs) as p: got=dict(zip(J,p.map(build,J)))
D=collections.defaultdict(list)
for f in files:
    row=[]
    for k in knobs:
        v=[got[k,f,s][0] for s in range(1,seeds+1) if got[k,f,s][0]]; row.append(f'{statistics.mean(v):.2f} ({min(v):.2f})' if v else '-')
        for s in range(1,seeds+1):
            a,b=got[knobs[0],f,s][0],got[k,f,s][0]
            if a and b: D[k].append(b-a)
    print(f'{os.path.basename(f)[:-2]:32}',' | '.join(f'{r:14}' for r in row),f'{statistics.mean(got[knobs[0],f,s][1] for s in range(1,seeds+1)):.0f} s',flush=True)
for k in knobs[1:]: print(f'{k:16} {statistics.mean(D[k]):+.3f} +- {statistics.stdev(D[k])/len(D[k])**.5:.3f}')
