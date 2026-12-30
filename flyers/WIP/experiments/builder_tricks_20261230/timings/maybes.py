"""The graphs of others.py for which another timing was a little lighter: again, with many seeds. usage: python maybes.py STEPS SEEDS SPEED:GRAPH.. (the files are in out/timings)"""
import sys,re,glob,statistics,importlib.util
from concurrent.futures import ThreadPoolExecutor
import subprocess,os; sys.path.insert(0,'tools'); from next_step import level
X=os.path.abspath('target/release/gc-tile3.exe'); O='flyers/WIP/experiments/builder_tricks_20261230/out/timings/'; steps,seeds=map(int,sys.argv[1:3])
def build(j):
    t,s=j; out=subprocess.run([X,'build','--timing',t,'--steps',str(steps),'--seed',str(s),'--builders','1'],capture_output=True,text=True).stdout
    m=re.search(r'loads \[([\d, ]+)\]',out); return level([int(x) for x in m[1].split(',')]) if m and '(0 problems)' in out else None
with ThreadPoolExecutor(9) as p:
    for g in sys.argv[3:]:
        v,i=g.split(':'); F=[f'{O}{v}_{i}_{k}.t' for k in range(9)]; F=[f for f in F if os.path.exists(f)]
        few=list(p.map(build,[(f,s) for f in F for s in range(101,107)])); mean=[statistics.mean([x for x in few[6*k:6*k+6] if x] or [99]) for k in range(len(F))]
        k=min(range(1,len(F)),key=lambda k:mean[k]); R=list(p.map(build,[(f,s) for f in (F[0],F[k]) for s in range(201,201+seeds)]))
        a,b=[[x for x in r if x] for r in (R[:seeds],R[seeds:])]; se=(statistics.variance(a)/len(a)+statistics.variance(b)/len(b))**.5
        print(f'{v} graph {i}: ours {statistics.mean(a):.2f} (best {min(a):.2f}), other {statistics.mean(b):.2f} (best {min(b):.2f}): {statistics.mean(b)-statistics.mean(a):+.2f} +- {se:.2f}',flush=True)
