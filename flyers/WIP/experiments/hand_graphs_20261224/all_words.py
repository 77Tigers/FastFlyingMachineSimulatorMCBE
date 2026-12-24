"""All words of MOVES moves in TICKS ticks (moves at least 2 ticks apart), and who can make the moves of whom without shoving. all_words.py EXE TICKS MOVES [GAPS,GAPS]
Per word: the movers that can make all its moves (alone), and in how many ways each move can be made. A word is written as its gaps: 2226 = mmmmww."""
import re,subprocess,sys,itertools,json
from concurrent.futures import ThreadPoolExecutor
exe,c,m=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); only=sys.argv[4].split(',') if len(sys.argv)>4 else None
words=sorted({min(g[i:]+g[:i] for i in range(m)) for g in itertools.product(range(2,c-2*m+3),repeat=m) if sum(g)==c}) if not only else [tuple(map(int,g)) for g in only]
def text(g,t=0):
    on={(t+sum(g[:i]))%c for i in range(m)}; return ''.join('1' if s in on else '0' for s in range(c))
name=lambda g:''.join(map(str,g))
def table(a):
    v,x,t=a; got=set()
    for l in subprocess.run([exe,'behaviours',text(v),text(x,t)],capture_output=True,text=True).stdout.splitlines():
        r=re.match(r'0 +(\d+) (push|pull): fires.*moves',l)
        if r and 'shoves' not in l: got.add((int(r[1]),r[2]))
    return a,got
seen=set(); jobs=[]
for v in words:
    for x in words:
        for t in range(c): 
            k=(v,text(x,t))
            if k not in seen: seen.add(k); jobs.append((v,x,t))
with ThreadPoolExecutor(6) as p: got=dict(p.map(table,jobs))
json.dump([[name(v),name(x),t,sorted(g)] for (v,x,t),g in got.items() if g],open(f'words_{c}_{m}.json','w'))
for v in words:
    alone=[]; ways={}
    for (a,x,t),g in got.items():
        if a!=v or not g: continue
        push={s for s,k in g if k=='push'}; pull={s for s,k in g if k=='pull'}
        for s,k in g: ways[s,k]=ways.get((s,k),0)+1
        if len(push|pull)==m: alone.append(f"{name(x)}+{t}({''.join(sorted(('b' if s in push and s in pull else 'p' if s in push else 'l') for s in push|pull))})")
    at=[sum(v[:i]) for i in range(m)]
    print(name(v),'alone:',' '.join(alone) or '-','| ways per move, push/pull:',' '.join(f"{ways.get((s,'push'),0)}/{ways.get((s,'pull'),0)}" for s in at))
