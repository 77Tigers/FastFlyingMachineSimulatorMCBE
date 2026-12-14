"""How much of the PL does the carry graph predict?  Run from the repo root (about 1 min).
Carry graph of every banked flyer (5 s limit each), then PL against blocks per body and against graph
features (leave-one-out log-linear fits)."""
import sys,os,glob,json,re,subprocess
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'tools'); import carry_graph as cg
orig=subprocess.run
def run(*a,**k):
    k['timeout']=5; return orig(*a,**k)
cg.subprocess.run=run
fs=[f for f in glob.glob('flyers/bank/**/*.flyer',recursive=True)]
def one(f):
    try:
        out=orig([cg.HOP,f,'44','40','4'],capture_output=True,encoding='utf-8',timeout=5).stdout
        nong=sum(1 for l in out.splitlines() if re.match(r'\s*\d+ (\S+)\s+(\S)',l) and not l.strip().startswith('pow'))
        pis=sum(1 for l in out.splitlines() if re.match(r'\s*\d+ [PS][+-][xyz]',l))
        g=cg.carry(f); g['nong']=nong; g['pis']=pis
        m=re.search(r'pl(\d+)',f.replace('\\','/')); g['pl']=int(m[1]) if m else None
        return g
    except Exception as e: return dict(file=f,err=type(e).__name__)
with ThreadPoolExecutor(8) as ex: r=list(ex.map(one,fs))
print(len(r),'ok',sum('err' not in x for x in r))
from collections import Counter; print(Counter(x['err'] for x in r if 'err' in x))
import numpy as np
r=[g for g in r if 'err' not in g]
rows=[]
for g in r:
    N=len(g['nodes']); cells=sum(n['cells'] for n in g['nodes']); B=cells+g['nong']; pl=max(n['max_load'] for n in g['nodes'])
    mv=[n['moves'] for n in g['nodes']]
    E=[e for e in g['edges'] if e['src']!=e['dst'] and e['moves']>=.05]
    m=np.mean(mv); P=g['period_slots']
    ok=N>=3 and m>0 and max(mv)-min(mv)<1e-6 and P<=30 and g['unowned_pistons']==0
    if not ok: continue
    pairs=len({(e['src'],e['dst']) for e in E}); pull=sum(e['moves'] for e in E if e['kind']=='pull'); tot=sum(e['moves'] for e in E)
    nb=len({frozenset((e['src'],e['dst'])) for e in E})
    out={};inn={}
    for e in E: out.setdefault(e['src'],set()).add(e['dst']); inn.setdefault(e['dst'],set()).add(e['src'])
    deg=max(len(out.get(n['id'],set())|inn.get(n['id'],set())) for n in g['nodes'])
    rows.append(dict(f=g['file'].split('/',2)[-1],N=N,B=B,cells=cells,nong=g['nong'],pis=g['pis'],pl=pl,bank=g['pl'],m=m,P=P,u=m/P,pairs=pairs,pull=pull/tot if tot else 0,pushes=tot/N,nb=nb,deg=deg))
print(len(rows),'usable; max load == folder PL:',sum(x['pl']==x['bank'] for x in rows))
for x in sorted(rows,key=lambda x:(x['pl'],x['f'])):
    print(f"{x['f'][:52]:52} N{x['N']:3} PL{x['pl']:3} B/N {x['B']/x['N']:5.1f} cells/N {x['cells']/x['N']:5.1f} rid/N {x['nong']/x['N']:4.1f} pis/N {x['pis']/x['N']:4.1f} u {x['u']:.3f} P{x['P']} nbr/N {2*x['nb']/x['N']:.1f} maxdeg {x['deg']} pull {x['pull']:.2f}")
A=lambda k:np.array([x[k] for x in rows],float)
N=A('N');pl=A('pl');B=A('B')
print('PL>=B/N violations',[(x['f'],x['pl'],x['B']/x['N']) for x in rows if x['pl']<x['B']/x['N']-1e-6])
q=pl/(B/N); print('PL/(B/N) median %.2f  quartiles %.2f %.2f max %.2f'%(np.median(q),*np.percentile(q,[25,75]),q.max()))
def loo(X,y,name):
    X=np.column_stack([np.ones(len(y))]+X); p=[]
    for i in range(len(y)):
        k=np.arange(len(y))!=i; c=np.linalg.lstsq(X[k],y[k],rcond=None)[0]; p.append(np.exp(X[i]@c))
    rel=np.abs(np.array(p)/np.exp(y)-1); print(f'{name:55} LOO median err {np.median(rel)*100:.0f}%  90th {np.percentile(rel,90)*100:.0f}%  corr {np.corrcoef(np.log(p),y)[0,1]:.2f}')
y=np.log(pl); f=[A('u'),A('pushes'),np.log(2*A('nb')/N),np.log(N),A('pull')]
loo([],y,'baseline constant'); loo([A('u')],y,'speed only'); loo(f[1:],y,'graph only (no timing)'); loo(f,y,'graph+speed'); loo([np.log(B/N)],y,'blocks per body'); loo([np.log(A('pis')/N)],y,'pistons per body')
loo(f+[np.log(A('pis')/N)],y,'graph+speed+pistons')
print('pistons per body == moves per cycle (within 0.15):',sum(abs(x['pis']/x['N']-x['m'])<.15 for x in rows),'of',len(rows))
