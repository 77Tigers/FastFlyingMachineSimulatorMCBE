import sys,re,os,subprocess,statistics; from concurrent.futures import ThreadPoolExecutor
sys.path[:0]=['tools','flyers/WIP/experiments/zoo_166_20261230']; from next_step import level
steps,seeds=sys.argv[1],int(sys.argv[2]); files=sys.argv[3:]; X=os.path.abspath('target/release/gc-free.exe'); G=os.path.abspath('target/release/graph-construct.exe'); import json
def bare(f):
    l=[int(x) for x in re.search(r'loads \[([\d, ]+)\]',subprocess.run([G,'timing',f],stdin=subprocess.DEVNULL,capture_output=True,text=True).stdout)[1].split(',')]; p=[0]*len(l)
    for c in json.loads(subprocess.run([G,'world',f],stdin=subprocess.DEVNULL,capture_output=True,text=True).stdout)['cells']: p[c[0]]+=c[1].split('(')[0] in ('Redstone','Rod','Observer')
    return level(l),level([a-b for a,b in zip(l,p)]),sum(p)
def b(j):
    f,s,free=j; o=f'target/zoo/fn_{os.path.basename(f)[:-2]}_{s}_{free}.flyer'; e={**os.environ}; e.pop('FREEPOWER',None)
    if free: e['FREEPOWER']='1'
    subprocess.run([X,'build','--timing',f,'--steps',steps,'--seed',str(s),'--builders','1','-o',o],stdin=subprocess.DEVNULL,capture_output=True,env=e)
    try: return bare(o)
    except Exception: return None
J=[(f,s,k) for f in files for s in range(1,seeds+1) for k in (0,1)]
with ThreadPoolExecutor(11) as p: got=dict(zip(J,p.map(b,J)))
for f in files:
    v=[[r for s in range(1,seeds+1) if (r:=got[f,s,k])] for k in (0,1)]; m=lambda q,i: statistics.mean(x[i] for x in q)
    print(f'{os.path.basename(f)[:-2]:42} usual: level {m(v[0],0):.2f}, without its power {m(v[0],1):.2f}, {m(v[0],2):.0f} power | free: without power {m(v[1],1):.2f} (best {min(x[1] for x in v[1]):.2f}), {m(v[1],2):.0f} power',flush=True)
