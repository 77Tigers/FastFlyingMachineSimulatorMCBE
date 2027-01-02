"""How good is the timing that the estimate chooses? Per graph: the chosen one against others that work, found by giving one or two segments (or a random few) other moves.
First all get one short build; then the best other one and the chosen one get the same number of new builds with new seeds, and only those count.
usage: python others.py SPEED GRAPHS STEPS"""
import sys,re,os,json,random,subprocess,statistics,time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'tools'); from next_step import level
X=os.path.abspath('target/release/gc-tile3.exe'); E='flyers/WIP/experiments/builder_tricks_20261230/'; O=E+'out/timings/'; os.makedirs(O,exist_ok=True)
speed,graphs,steps=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); TRY,NEW=8,4
def ask(head,sets):
    t=''.join(f'{head}words {" ".join(w)}\nend\n' if w else f'{head}end\n' for w in sets)
    return [json.loads(l) for l in subprocess.run([X,'estimate','--many'],input=t,capture_output=True,text=True).stdout.splitlines()]
def build(j):
    t,s=j; out=subprocess.run([X,'build','--timing',t,'--steps',str(steps),'--seed',str(s),'--builders','1'],capture_output=True,text=True).stdout
    m=re.search(r'loads \[([\d, ]+)\]',out); return level([int(x) for x in m[1].split(',')]) if m and '(0 problems)' in out else None
def prepare(i):
    text=open(f'{E}out/{speed}_{i}.t').read(); words=re.findall(r'word (\d+)',text); n,c,m=len(words),len(words[0]),words[0].count('1'); rng=random.Random(i)
    if any('dot' in l for l in text.splitlines()): return None
    head=f'graph {n} {m} {c}\n'+''.join(l+'\n' for l in text.splitlines() if l.startswith('arrow'))
    first=ask(head,[None])[0]
    if not first or not first['timing'].get('words'): return None
    own=first['timing']['words']; pool=sorted({w[-2*k:]+w[:-2*k] for w in set(own)|set(words) for k in range(c//2)}); sets=set()
    for _ in range(3000):
        if len(sets)>=500: break
        w=list(own)
        for s in rng.sample(range(n),rng.choice([1,1,2,2,3,n//2])): w[s]=rng.choice(pool)
        if w!=own: sets.add(tuple(w))
    got=[(a['burden'],a['pl'],w,a) for w,a in zip(sorted(sets),ask(head,sorted(sets))) if a and a['timing'].get('words')]
    got.sort(key=lambda x:x[:3]); keep=[(first['burden'],first['pl'],own,first)]+got[:TRY]
    files=[]
    for k,(b,p,w,a) in enumerate(keep):
        f=f'{O}{speed}_{i}_{k}.t'; open(f,'w',newline='\n').write(a['timing']['text']); files.append((f,round(b,2),p))
    return i,n,len(got),len(sets),files
T=time.time()
with ThreadPoolExecutor(7) as p:
    G=[g for g in p.map(prepare,range(graphs)) if g]; print(len(G),'graphs,',round(time.time()-T),'s',flush=True)
    jobs=[(f[0],1) for g in G for f in g[4]]; first=dict(zip(jobs,p.map(build,jobs)))
    pick={g[0]:min(g[4][1:],key=lambda f:first[f[0],1] or 99) for g in G if len(g[4])>1}
    jobs=[(f,s) for g in G if g[0] in pick for f in (g[4][0][0],pick[g[0]][0]) for s in range(11,11+NEW)]; again=dict(zip(jobs,p.map(build,jobs)))
D=[]
for i,n,ok,tried,files in G:
    if i not in pick: print(i,n,'segments: no other timing among',tried); continue
    a,b=[[again[f,s] for s in range(11,11+NEW) if again[f,s]] for f in (files[0][0],pick[i][0])]
    if not a or not b: print(i,n,'not built'); continue
    d=statistics.mean(b)-statistics.mean(a); D.append(d)
    print(f'{speed} graph {i:2} {n:2} segments, {ok:3} of {tried} others work | chosen {statistics.mean(a):.2f} best {min(a):.2f} (estimate {files[0][1]}) | other {statistics.mean(b):.2f} best {min(b):.2f} (estimate {pick[i][1]}) | {d:+.2f}')
if len(D)>1: print(f'{speed}: other timing {statistics.mean(D):+.3f} +- {statistics.stdev(D)/len(D)**.5:.3f}, lighter by more than 0.3 for {sum(d<-.3 for d in D)} of {len(D)}, heavier for {sum(d>.3 for d in D)}; {time.time()-T:.0f} s')
