"""Two builders on the same timings with the same seeds. usage: python versus.py EXE EXE STEPS SEEDS JOBS TIMING.t.."""
import sys,re,os,subprocess,statistics,time
from concurrent.futures import ThreadPoolExecutor
a,b,steps,seeds,jobs=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]); files=sys.argv[6:]
sys.path.insert(0,'tools'); from next_step import level
def build(j):
    x,f,s=j; t=time.time(); out=subprocess.run([os.path.abspath(f'target/release/{x}.exe'),'build','--timing',f,'--steps',steps,'--seed',str(s),'--builders','1'],capture_output=True,text=True,stdin=subprocess.DEVNULL).stdout
    m=re.search(r'loads \[([\d, ]+)\]',out); l=[int(v) for v in m[1].split(',')] if m and '(0 problems)' in out else None
    return l and level(l), time.time()-t, l and sum(l)
J=[(x,f,s) for f in files for s in range(seeds) for x in (a,b)]; D=[]
with ThreadPoolExecutor(jobs) as p:
    left={f:2*seeds for f in files}; got={}
    for j,r in zip(J,p.map(build,J)):
        got[j]=r; f=j[1]; left[f]-=1
        if left[f]: continue
        v=[[got[x,f,s] for s in range(seeds)] for x in (a,b)]; k=[[q for q in one if q[0]] for one in v]
        if not k[0] or not k[1]: print(os.path.basename(f),'failed',len(k[0]),len(k[1])); continue
        m=lambda q,i: statistics.mean(o[i] for o in q); d=m(k[1],0)-m(k[0],0); D.append(d)
        print(f'{os.path.basename(f)[:-2]:26} {a} {m(k[0],0):6.2f} best {min(q[0] for q in k[0]):6.2f} | {b} {m(k[1],0):6.2f} best {min(q[0] for q in k[1]):6.2f} | {d:+.2f} | blocks {m(k[0],2):.0f} {m(k[1],2):.0f} | s {m(v[0],1):.0f} {m(v[1],1):.0f}',flush=True)
print(f'{statistics.mean(D):+.3f}')
