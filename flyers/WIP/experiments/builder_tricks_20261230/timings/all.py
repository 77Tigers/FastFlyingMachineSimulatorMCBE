import subprocess,itertools,json,os,collections
from concurrent.futures import ThreadPoolExecutor
X=os.path.abspath('target/release/gc-tile3.exe')
A="arrow 0 push 1 2\narrow 2 push 1 1\narrow 3 push 2 2\narrow 2 pull 3 1\narrow 4 push 3 2\narrow 1 pull 2 1\narrow 1 pull 0 1\n"
W={'mwmw':'10001000','wmwm':'00100010','mmww':'10100000','wmmw':'00101000','wwmm':'00001010','mwwm':'10000010'}
sets=[('mwmw',)+c for c in itertools.product(W,repeat=4)]+[('mmww',)+c for c in itertools.product(W,repeat=4)]
def go(C):
    t=''.join(f'graph 5 2 8\n{A}words {" ".join(W[w] for w in c)}\nend\n' for c in C)
    return [(c,json.loads(l)) for c,l in zip(C,subprocess.run([X,'estimate','--many'],input=t,capture_output=True,text=True).stdout.splitlines())]
P=[sets[i::9] for i in range(9)]
with ThreadPoolExecutor(8) as p: R=[x for y in p.map(go,P) for x in y]
print(len(R)); print(collections.Counter((type(r).__name__, str(r and r.get('timing',{}).get('reason'))) for _,r in R))
ok=[(r['pl'],c) for c,r in R if r and r['timing'].get('words')]
for x in sorted(ok)[:12]: print(x)
print(len(ok))
import re,sys
sys.path.insert(0,'tools'); from next_step import level
D={c:r for c,r in R}
def key(r): return (r['pl'],r.get('burden',0),r.get('expected',0))
print({k:(v if not isinstance(v,(list,dict)) else '..') for k,v in ok and D[ok[0][1]].items()})
order=sorted((key(D[c]),c) for p,c in ok); shown=('mwmw','wmwm','mwmw','wmwm','mwmw')
print('shown on the page',key(D[shown]),'rank',[c for _,c in order].index(shown)+1,'of',len(order))
def build(j):
    c,s=j; f='target/big/q/w_'+'_'.join(c); open(f+'.t','w',newline='\n').write(D[c]['timing']['text'])
    out=subprocess.run([X,'build','--timing',f+'.t','--steps','2500','--seed',str(s),'--builders','1','-o',f+f'_{s}.flyer'],capture_output=True,text=True).stdout
    m=re.search(r'loads \[([\d, ]+)\]',out); return c,level([int(x) for x in m[1].split(',')]) if m and '(0 problems)' in out else 99
J=[(c,s) for c in dict.fromkeys([shown]+[c for _,c in order]) for s in (1,2)]
with ThreadPoolExecutor(8) as p: B=list(p.map(build,J))
b=collections.defaultdict(list)
for c,l in B: b[c].append(round(l,2))
for c in sorted(b,key=lambda c:min(b[c]))[:12]+[shown]: print(b[c],'estimate',[round(x,2) for x in key(D[c])],*c)
