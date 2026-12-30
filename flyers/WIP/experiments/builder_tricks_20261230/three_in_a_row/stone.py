import sys,itertools,collections; sys.path.insert(0,'out/three_in_a_row'); import hand
from concurrent.futures import ThreadPoolExecutor
W=hand.row(); made=lambda s,t: sum(W[s][u]=='1' for u in range(t))
base=set(l.strip() for l in hand.check([],'b').stdout.splitlines()[1:-1])
def go(a):
    q,s,o,src,stone=a; t=2*q; x=2*q
    r=hand.check([(s,stone,-1,0,x-made(s,t)),(o,src,-2,0,x-made(o,t))],f'z{q}_{s}_{o}_{src[0]}{stone[0]}'); now=set(l.strip() for l in r.stdout.splitlines()[1:-1])
    gone=[l for l in base-now if 'no power' in l and l.startswith(f'piston {q}')]
    new=[l for l in now-base if not any(k in l for k in('connected','hit 0','nothing','loose'))]
    return a,bool(gone),new
J=[(q,s,o,src,'Stone') for q in range(3) for s in range(10) for o in range(10) if s!=o for src in('Observer:2','Rod:2')]+[(q,s,o,src,'Terracotta') for q in range(3) for s in range(10) for o in range(10) if s!=o for src in('Observer:2','Rod:2')]
ok=collections.defaultdict(list); why=collections.Counter()
with ThreadPoolExecutor(6) as p:
    for a,g,new in p.map(go,J):
        if g and not new: ok[a[0]].append(a)
        elif g: why[a[0],new[0][:14],new[0][new[0].index(' and '):][:14] if ' and ' in new[0] else '']+=1
        else: why[a[0],'no power']+=1
for q in range(3): print('P',q+1,len(ok[q]),[(W[s],W[o],src) for _,s,o,src,_ in ok[q]][:12])
print(why.most_common(12))
r=hand.check([(3,'Stone',-1,0,0-made(3,0)),(0,'Observer:2',-2,0,0)],'one'); print(r.stdout[:900])
