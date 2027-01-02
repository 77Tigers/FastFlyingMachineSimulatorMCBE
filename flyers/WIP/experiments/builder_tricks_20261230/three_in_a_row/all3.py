import sys,itertools,collections; sys.path.insert(0,'out/three_in_a_row'); import hand
from concurrent.futures import ThreadPoolExecutor
W=hand.row(); made=lambda s,t: sum(W[s][u]=='1' for u in range(t))
base=set(l.strip() for l in hand.check([],'b').stdout.splitlines()[1:-1])
SIDE=[((-1,0),(-2,0),2),((0,1),(0,2),5),((0,-1),(0,-2),4)]
def cells(q,s,o,src,stone):
    a,b,d=SIDE[q]; t=2*q; return [(s,stone,*a,2*q-made(s,t)),(o,f'{src}:{d}',*b,2*q-made(o,t))]
def look(c,n):
    now=set(l.strip() for l in hand.check(c,n).stdout.splitlines()[1:-1]); return [l for l in now-base if not any(k in l for k in('connected','hit 0','nothing','loose'))],[l for l in now if 'no power' in l],now
def one(a):
    new,no,_=look(cells(*a),'q'+'_'.join(map(str,a))); return a,not new and not any(l.startswith(f'piston {a[0]}') for l in no)
J=[(q,s,o,src,st) for q in range(3) for s in range(5) for o in range(5) if s!=o for src in('Observer','Rod') for st in('Stone','Terracotta')]
with ThreadPoolExecutor(8) as p: good=collections.defaultdict(list); [good[a[0]].append(a) for a,ok in p.map(one,J) if ok]
print({q+1:[(s,o,src,st) for _,s,o,src,st in good[q]] for q in range(3)})
T=[t for t in itertools.product(good[0],good[1],good[2])]; print(len(T),'combinations')
def three(t):
    new,no,now=look(sum((cells(*a) for a in t),[]),'t'+str(abs(hash(t)))); return t,not new and not no,now
with ThreadPoolExecutor(8) as p: R=[(t,now) for t,ok,now in p.map(three,T[:1500]) if ok]
print(len(R),'work together'); 
for t,now in R[:4]: print([(s,o,src,st) for _,s,o,src,st in t])
if R: print('\n'.join(sorted(R[0][1])))
