# Two pushers in a row (back, front) of segment 0: which power do the rules of the builder accept for each? For any word of moves and rests.
import subprocess,os,sys,re,collections,itertools
from concurrent.futures import ThreadPoolExecutor
X=os.path.abspath('target/release/gc-tile3.exe'); O=32768; D='target/big/fly/two/'
M,N=int(sys.argv[1]),int(sys.argv[2]); C=2*N      # moves, slots
W=[''.join('1' if u%2==0 and (u//2-l)%N<M else '0' for u in range(C)) for l in range(N)]
made=lambda s,k: sum(W[s][u]=='1' for u in range(2*k))
def text(i,j,cells):
    b=N-M    # one glue block of this one brings the back piston home, and that pushes the front one; what is pushed carries the back one before it fires
    T=[f'word {w} {"honey" if s==b else "slime"}' for s,w in enumerate(W)]
    T+=[f'cell {s} {k} {O+y} {O+z} {O+x}' for s,k,y,z,x in [(0,'Glue',0,0,2),(b,'Glue',1,0,0)]+([(0,'Glue',0,1,0)] if i else [])+cells]
    for q,k in enumerate((i,j)):
        mv=[u for u in range(N) if u<k or u>=k+N-M]
        by=' '.join('-' if t%2 or t//2 not in mv else '0' if t//2<k else str(b) for t in range(C))
        T+=[f'piston 0 0 1 {10+q} {O} {O} {O+q}',f"role {2*k}:0 0 {','.join(str(2*u) for u in mv)} - - {by}"]
    return '\n'.join(T)+'\n'
def check(L):
    n=[]
    for name,t in L: open(D+name+'.txt','w',newline='\n').write(t); n.append(D+name+'.txt')
    out=subprocess.run([X,'check',*n],capture_output=True,text=True).stdout; R={}
    for l in out.splitlines():
        if m:=re.match(r'(?:ok|BAD)\s+(\S+?)\.txt:',l): cur=R.setdefault(os.path.basename(m[1]),set())
        elif l.startswith('      '): cur.add(l.strip())
    return R
SIDES=[(-1,0),(0,1),(0,-1),(1,0)]; NEXT=SIDES
dr={(1,0):2,(-1,0):3,(0,1):4,(0,-1):5}
def ways(q,k):
    x=q+k; spots=[(l,x) for l in SIDES]+([((0,0),x-1)] if q==0 else [])
    for l,px in spots:
        for s in range(N):
            at=lambda s,p: p-made(s,k)
            face=1 if l==(0,0) else dr[-l[0],-l[1]]
            yield 'redstone',[(s,'Redstone',*l,at(s,px))]
            for g in('Observer','Rod'): yield g.lower(),[(s,f'{g}:{face}',*l,at(s,px))]
            for a in NEXT:
                m=(l[0]+a[0],l[1]+a[1])
                if m==(0,0): continue
                for o in range(N):
                    if o==s: continue
                    for g in('Observer','Rod'): yield g.lower()+' through stone',[(s,'Stone',*l,at(s,px)),(o,f'{g}:{dr[-a[0],-a[1]]}',*m,at(o,px))]
if __name__=='__main__':
    pairs=list(itertools.combinations(range(M),2)); base=check([(f'b{i}{j}',text(i,j,[])) for i,j in pairs])
    if '-v' in sys.argv: print(base)
    J=[(i,j,q,kind,c) for i,j in pairs for q in(0,1) for kind,c in ways(q,(i,j)[q])]
    res=collections.defaultdict(collections.Counter)
    def one(z):
        z0,L=z; r=check([(f'w{z0+n}',text(i,j,c)) for n,(i,j,q,kind,c) in enumerate(L)]); return [(x,r[f'w{z0+n}']) for n,x in enumerate(L)]
    B=[(k,J[k:k+100]) for k in range(0,len(J),100)]
    with ThreadPoolExecutor(8) as p:
        for part in p.map(one,B):
            for (i,j,q,kind,c),r in part:
                b=base[f'b{i}{j}']; P=[l for l in b if l.startswith(f'piston {q} ') and 'power' in l]
                assert P,(i,j,q,b)
                skip=('pieces','hit 0','nothing')
                if all(l not in r for l in P) and not [l for l in r-b if not any(s in l for s in skip)]: res[i,j,q][kind]+=1
    print(M,'moves of',N,W[0],len(J),'ways tried')
    for i,j in pairs: print(f'  fire in slots {i},{j}: back',dict(res[i,j,0]),'| front',dict(res[i,j,1]))
