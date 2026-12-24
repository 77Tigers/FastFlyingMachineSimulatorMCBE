"""Flyers with few blocks: every set of N segments with words of MOVES moves in TICKS ticks where the others can make all moves, any arrows allowed, each built briefly.
small.py EXE OUT SECONDS TICKS MOVES N [STEPS] [WORDS]   WORDS: only these gaps, like 2226,2244. Prints those with the fewest blocks. EXE: any graph-construct;
for few blocks one with a low price growth is better. Sets that move the same up to a turn of the clock count once; in a random order if there are too many."""
import itertools,os,random,re,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from words import turn
exe,out,secs,c,m,n=sys.argv[1],sys.argv[2],float(sys.argv[3]),*map(int,sys.argv[4:7]); steps=sys.argv[7] if len(sys.argv)>7 else '3000'; only=sys.argv[8].split(',') if len(sys.argv)>8 else None
os.makedirs(out,exist_ok=True); end=time.time()+secs
def gaps(k,total): return [(total,)] if k==1 else [(g,)+r for g in range(2,total-2*(k-1)+1) for r in gaps(k-1,total-g)]
kinds=sorted({min(g[i:]+g[:i] for i in range(m)) for g in gaps(m,c)})
if only: kinds=[k for k in kinds if ''.join(map(str,k)) in only]
words=sorted({turn(''.join('1'+'0'*(g-1) for g in k),t) for k in kinds for t in range(c)})
sets=set()
for s in itertools.combinations_with_replacement(words,n):
    sets.add(min(tuple(sorted(turn(w,t) for w in s)) for t in range(c)))
sets=sorted(sets); random.Random(1).shuffle(sets); print(len(words),'words,',len(sets),'sets',flush=True); done=[]; tried=[0]
def one(s):
    if time.time()>end: return
    tried[0]+=1
    t=subprocess.run([exe,'free',*s],capture_output=True,text=True).stdout; name='_'.join(s)
    f=f'{out}/{name}.t'; open(f,'w').write(t)
    try: o=subprocess.run([exe,'build','--timing',f,'--steps',steps,'--seed','1','-o',f[:-1]+'flyer'],capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired: o=''
    r=re.search(r'loads \[(.*?)\], flies',o)
    if r: L=list(map(int,r[1].split(','))); done.append((sum(L),max(L),L,name))
    else: os.remove(f)
with ThreadPoolExecutor(6) as p: list(p.map(one,sets))
print(tried[0],'tried,',len(done),'fly')
for x in sorted(done)[:15]: print(*x)
