"""cmp.py OLD NEW STEPS SEEDS [ONLY]: old,new,new,old after each other per graph and seed; ratio of CPU per graph with error"""
import sys,glob,os,subprocess,hashlib,math,statistics as st,ctypes,tempfile
from ctypes import wintypes as W
S=os.path.dirname(os.path.abspath(__file__)); G='flyers/WIP/experiments/builder_lab_20261225/graphs/'
def cpu(p):
    t=[W.FILETIME() for _ in range(4)]; ctypes.windll.kernel32.GetProcessTimes(W.HANDLE(int(p._handle)),*map(ctypes.byref,t)); return sum((x.dwHighDateTime<<32|x.dwLowDateTime) for x in t[2:])/1e7
def run(exe,f,steps,seed):
    o=tempfile.mktemp(dir=S); p=subprocess.Popen([os.path.join(S,exe+'.exe'),'build','--timing',f,'--steps',str(steps),'--seed',str(seed),'-o',o],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); p.wait()
    h=hashlib.sha256(open(o,'rb').read()).hexdigest() if os.path.exists(o) else None
    if h: os.remove(o)
    return cpu(p),h,p.returncode
old,new,steps,seeds=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); only=sys.argv[5] if len(sys.argv)>5 else ''
per=[]
for f in sorted(glob.glob(G+'*.t')):
    if only not in f: continue
    r=[];same=True;a=b=0
    for s in range(1,seeds+1):
        q=[run(e,f,steps,s) for e in(old,new,new,old)]; same&=len({x[1] for x in q})==1
        if len({x[1] for x in q})>1: print(f,s,[(round(x[0],2),str(x[1])[:8],x[2]) for x in q])
        r+= [math.log(q[1][0]/q[0][0]),math.log(q[2][0]/q[3][0])]; a+=(q[0][0]+q[3][0])/2; b+=(q[1][0]+q[2][0])/2
    m=st.mean(r); per.append(m); print(f"{os.path.basename(f)[:-2]:28} {a/seeds:6.2f} s -> {b/seeds:6.2f} s  x{math.exp(m):.3f} +- {st.stdev(r)/len(r)**.5:.3f}  {'same' if same else 'DIFFERENT'}",flush=True)
print(f"all: x{math.exp(st.mean(per)):.3f} +- {st.stdev(per)/len(per)**.5 if len(per)>1 else 0:.3f}")
