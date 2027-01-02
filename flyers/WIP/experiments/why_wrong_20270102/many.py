"""Ranks versions of the estimate on the whole database: many.py COUNT SPEED,SPEED,.. NAME=EXE[:WAY]..   Link with the lightest build of each graph, also of the lightest third (by the first version), and the error that one line leaves."""
import sys,os,json,sqlite3,random,subprocess,numpy as np; from concurrent.futures import ThreadPoolExecutor
sys.path.append('../../../../tools'); import next_step,judge_estimate as J
d=sqlite3.connect('file:../../../data/builds.sqlite?mode=ro',uri=True)
def ask(exe,way,T):
    def part(i):
        t=''.join(f"graph {t.count('word')} {t.split()[1].count('1')} {len(t.split()[1])}\n"+''.join(l+'\n' for l in t.splitlines() if l.startswith('arrow'))+'words '+' '.join(l.split()[1] for l in t.splitlines() if l.startswith('word'))+'\nend\n' for t in T[i::12])
        return subprocess.run([os.path.abspath(exe),'estimate','--many'],input=t,capture_output=True,text=True,env=dict(os.environ,WAY=way)).stdout.splitlines()
    with ThreadPoolExecutor(12) as P: O=list(P.map(part,range(12)))
    return [J.expected(json.loads(O[i%12][i//12])) for i in range(len(T))]
for sp in sys.argv[2].split(','):
    m,c=map(float,sp.split('/')); G=[(i,'\n'.join([f'word {x}' for x in w.split()]+[f'arrow {v} {k} {s} {int(n)}' for v,k,s,n in json.loads(a)])) for i,w,a in d.execute("select id,words,arrows from graphs where moves=? and cycle=? and words!=''",(m,int(c))) if all(x[3]==int(x[3]) for x in json.loads(a))]
    random.Random(1).shuffle(G); G=G[:int(sys.argv[1])]; Y={}
    for g,l,s in d.execute("select graph,loads,steps from builds join graphs on graphs.id=graph where moves=? and cycle=?",(m,int(c))): y=next_step.level(json.loads(l))+.35*np.log((s or 4000)/36000); Y[g]=min(Y.get(g,99),y)
    V={n:ask(*(x.split(':')+['0'])[:2],[t for _,t in G]) for n,x in (a.split('=') for a in sys.argv[3:])}; ok=[j for j in range(len(G)) if G[j][0] in Y and all(v[j] is not None for v in V.values())]
    y=np.array([Y[G[j][0]] for j in ok]); first=None; out=[]
    for n,v in V.items():
        e=np.array([v[j] for j in ok]); first=e if first is None else first; low=y<=np.quantile(y,.33); lk=lambda k:np.corrcoef(J.ranks(list(e[k])),J.ranks(list(y[k])))[0,1]
        out.append(f"{n} {lk(slice(None)):.3f} {lk(first<=np.quantile(first,.33)):.3f} err {np.std(y-np.polyval(np.polyfit(e,y,1),e)):.2f}")
    print(sp,len(ok),' | '.join(out),flush=True)
