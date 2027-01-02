"""How steep should the sum over the segments be? base.py EXE   `expected` is log2 of a sum of 2^weight, so twice as many segments count as 1 PL more. Here with other bases, on builds of all timings: order, and how much too heavy it makes a graph per doubling of its size."""
import sys,os,collections,statistics as st
import numpy as np
sys.path.append('../../../../tools'); import graphs,next_step,judge_estimate as J
exe=sys.argv[1]; D=collections.defaultdict(list)
for held,logs in ((False,['out/first.jsonl','out/old.jsonl']),(True,['out/first.jsonl'])):
    R=list(J.read(logs,held)); S=J.ask(exe,[r['text'] for r,_ in R],4)
    for (r,y),s in zip(R,S):
        if J.expected(s) is None: continue
        g=graphs.parse(r['text']); n=len(g[0]); torn=np.zeros(n); pulls=np.zeros(n)
        for (k,v) in zip([l.split() for l in r['text'].splitlines() if l.startswith('arrow')],s['strain']):
            a,b=int(k[1]),int(k[3]); torn[a]+=v; torn[b]+=v; pulls[a]+=int(k[4])*(k[2]=='pull')
        p=s['parts']; X=np.c_[s['loads'],[q['power'] for q in p],[q['redstone'] for q in p],np.sqrt(torn),pulls>1]
        D['H' if held else 'old' if 'lesson' in r['name'] or r['name'][0] not in 'Nm' else 'new',r['name']].append((X,y,n,s['expected']))
D={k:v for k,v in D.items() if len(v)>=20}
def show(name,f):
    out=[]
    for kind in ('new','old','H'):
        o,sl,rm,part=[],[],[],[]
        for k,v in D.items():
            if k[0]!=kind: continue
            e=np.array([f(x) for x,*_ in v]); y=np.array([a[1] for a in v]); l=np.log2([a[2] for a in v]); o.append(J.linked(list(e),list(y))); part.append(J.part(list(zip(e,y)),draws=600)[1]); rm.append(np.std(y-e))
            if l.std()>.15: sl.append(np.polyfit(l,y-e,1)[0])
        out.append(f'{kind}: order {np.mean(o):.3f} part {np.mean(part):.2f} spread {np.mean(rm):.2f} size {np.mean(sl) if sl else 0:+.2f}')
    print(f'{name:28}',' | '.join(out),flush=True)
C=np.array([1,.5,-1,.5,-1])
if __name__=='__main__':
    print({k[0]+k[1]:len(v) for k,v in D.items()})
    for b in (1.6,2,2.5,3,4,6,10,50): show(f'base {b}',lambda x:np.log(np.sum(b**(x@C)))/np.log(b))
    for b in (3,4,6):
        for c in ([1,.5,-.7,.5,-1],[1,.5,-.5,.5,-.5],[1,.7,-1,.5,-1],[1,.3,-1,.5,-1],[1,.5,-1,.7,-1],[1,.5,-1,.3,-1]): show(f'base {b} {c[1:]}',lambda x:np.log(np.sum(b**(x@np.array(c))))/np.log(b))
