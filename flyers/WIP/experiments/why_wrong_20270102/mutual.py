import sys,numpy as np
import forms; V=forms.V; b=V.base
def mutual(x):
    if 'mut' not in x:
        n=len(x['load']); by={}
        for v,s,p,k in x['near']: by.setdefault((v,s),0); by[v,s]+=k
        m=np.zeros(n); lo=np.zeros(n)
        for (v,s),k in by.items():
            if (s,v) in by: m[v]+=1; lo[v]+=min(k,by[s,v])
        x['mut'],x['mlo']=m,lo
        ni=[set() for _ in range(n)]
        for v,s,_,_ in x['near']: ni[v].add(s); ni[s].add(v)
        x['part']=np.array([len(q) for q in ni],float)
    return x
def M(k): return lambda x:mutual(x)[k]
if __name__=='__main__':
    V.show('now',b)
    for a in (.25,.5,.75,1,1.5): V.show(f'moves each other -{a} per partner',lambda x:b(x)-a*M('mut')(x))
    for a in (.25,.5): V.show(f'  per shared move -{a}',lambda x:b(x)-a*M('mlo')(x))
    for a in (.25,.5,1): V.show(f'  once per segment -{a}',lambda x:b(x)-a*(M('mut')(x)>0))
    for a in (.5,1): V.show(f'  whole flyer: PL -{a} per pair / size',lambda x:b(x)-a*M('mut')(x).sum()/len(x['load']))
    for p in (.1,.2,.3): V.show(f'pistons +{p}',lambda x:b(x)+p*x['pist'])
    for p in (.1,.2): 
        for a in (.5,.75): V.show(f'pistons +{p}, each other -{a}',lambda x:b(x)+p*x['pist']-a*M('mut')(x))
        V.show(f'pistons +{p}, each other -.5, way -.25',lambda x:b(x)+p*x['pist']-.5*M('mut')(x)-.25*x['far'])
