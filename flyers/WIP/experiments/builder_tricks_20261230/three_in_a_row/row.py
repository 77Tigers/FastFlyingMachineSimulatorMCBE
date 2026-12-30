import subprocess,os,sys,itertools,collections,random
from concurrent.futures import ThreadPoolExecutor
X=os.path.abspath('target/release/gc-tile3.exe'); O=32768
W=[''.join('1' if (t-2*l)%10 in(0,2,4) else '0' for t in range(10)) for l in range(5)]
made=lambda s,t: sum(W[s][u]=='1' for u in range(t))
MAT=['slime','slime','honey','slime','honey']
A=[(0,'Glue',0,0,3),(0,'Glue',0,1,3),(0,'Glue',0,1,2),(0,'Glue',0,1,1)]
B=[(2,'Glue',1,0,k) for k in range(3)]
def text(cells,mat=MAT):
    T=[f'word {w} {m}' for w,m in zip(W,mat)]+[f'cell {s} {k} {O+y} {O+z} {O+x}' for s,k,y,z,x in A+B+cells]
    for q,(shot,moves) in enumerate([(0,(4,6,8)),(2,(0,6,8)),(4,(0,2,8))]):
        by=' '.join('-' if t not in moves else '2' if t in(4,6,8) else '0' for t in range(10))
        T+=[f'piston 0 0 1 {10+q} {O} {O} {O+q}',f"role {shot}:0 0 {','.join(map(str,moves))} - - {by}"]
    return '\n'.join(T)+'\n'
def check(cells,name,mat=MAT):
    f=f'target/big/fly/{name}.txt'; open(f,'w',newline='\n').write(text(cells,mat)); return set(l.strip() for l in subprocess.run([X,'check',f],capture_output=True,text=True).stdout.splitlines()[1:-1])
skip=('pieces','hit 0','nothing')
real=lambda S:[l for l in S if not any(k in l for k in skip)]
D={(0,-1):2,(0,1):3}
def d(a,b):  # direction from lane a to lane b
    return {(1,0):2,(-1,0):3,(0,1):4,(0,-1):5}[b[0]-a[0],b[1]-a[1]]
SIDES=[(-1,0),(0,1),(0,-1),(1,0)]
def ways(q):
    out=[]; t=2*q
    for l in SIDES:
        for s in range(5):
            out.append((q,((s,'Redstone',*l,2*q-made(s,t)),)))
            for o in range(5):
                for m in [(l[0]+a,l[1]+b) for a,b in((1,0),(-1,0),(0,1),(0,-1))]:
                    if m==(0,0): continue
                    for src in('Observer','Rod'):
                        for st in('Stone','Terracotta'):
                            if s!=o: out.append((q,((s,st,*l,2*q-made(s,t)),(o,f'{src}:{d(m,l)}',*m,2*q-made(o,t)))))
    return out
if __name__=='__main__':
    b=check([],'base'); print('\n'.join(sorted(b)))
    J=[w for q in range(3) for w in ways(q)]; good=collections.defaultdict(list)
    def one(w):
        r=real(check(list(w[1]),'w'+str(abs(hash(w))))); return w,not [l for l in r if l not in b] and not any(l.startswith(f'piston {w[0]}') and 'power' in l for l in r)
    with ThreadPoolExecutor(8) as p:
        for w,ok in p.map(one,J):
            if ok: good[w[0]].append(w)
    print(len(J),{q+1:len(good[q]) for q in range(3)},{q+1:collections.Counter(w[1][0][2:4] for w in good[q]) for q in range(3)})
    import pickle; pickle.dump(dict(good),open('target/big/fly/good.pkl','wb'))
