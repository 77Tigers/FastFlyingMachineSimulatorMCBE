"""Going on from flyers: how many steps pay best? onward.py EXE SEEDS JOBS STEPS,STEPS,.. FLYER.."""
import sys,os,time,collections,statistics as st
from concurrent.futures import ThreadPoolExecutor
sys.path.append('../../../../tools'); import graphs,next_step
exe,seeds,jobs,ladder=os.path.abspath(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),list(map(int,sys.argv[4].split(','))); os.makedirs('out/onward',exist_ok=True); D=collections.defaultdict(list)
def one(j):
    f,steps,seed=j; g,loads=graphs.look(exe,f); t=time.time(); new=graphs.build(exe,g,steps,seed,f'out/onward/{os.path.basename(f)[:-6]}_{steps}_{seed}',builders=1,old=f)
    if new: D[f,steps].append((float(next_step.level(new)-next_step.level(loads)),time.time()-t))
with ThreadPoolExecutor(jobs) as p: list(p.map(one,[(f,s,k) for k in range(seeds) for s in ladder for f in sys.argv[5:]]))
for (f,s),v in sorted(D.items()):
    sec=st.mean(x[1] for x in v); print(os.path.basename(f)[:24],s,len(v),'lighter by',' '.join(f'{-x[0]:.2f}' for x in sorted(v)),f'| {sec:.0f} s | middle gain per 100 s {100*st.mean(max(0,-x[0]) for x in v)/sec:.2f}')
