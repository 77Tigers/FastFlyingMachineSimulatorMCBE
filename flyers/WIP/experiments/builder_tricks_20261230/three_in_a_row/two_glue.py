# Is there any glue at all that brings both pistons of a row home? All sets of up to 4 blocks beside the row, one per side, any segment.
import sys; sys.path.insert(0,'target/big/fly'); from two import *
def text2(i,j,cells,mat):
    T=[f'word {w} {"slime" if (mat>>s)&1 else "honey"}' for s,w in enumerate(W)]
    T+=[f'cell {s} Glue {O+y} {O+z} {O+x}' for s,y,z,x in [(0,0,0,2)]+cells]
    for q,k in enumerate((i,j)):
        mv=[u for u in range(N) if u<k or u>=k+N-M]
        by=[]
        for t in range(C):
            u=t//2
            if t%2 or u not in mv: by.append('-'); continue
            at=lambda p: p
            pos=q+sum(v<u for v in mv)
            c=[s for s,y,z,x in cells if x+made(s,u)==pos and W[s][t]=='1']
            by.append(str(c[0]) if c else '0')
        T+=[f'piston 0 0 1 {10+q} {O} {O} {O+q}',f"role {2*k}:0 0 {','.join(str(2*u) for u in mv)} - - {' '.join(by)}"]
    return '\n'.join(T)+'\n'
skip=('pieces','hit ','nothing','no power')
def run(L):
    B=[(k,L[k:k+100]) for k in range(0,len(L),100)]
    def one(z):
        r=check([(f'g{z[0]+n}',text2(i,j,c,1)) for n,(i,j,c) in enumerate(z[1])])
        return [(x,[l for l in r[f'g{z[0]+n}'] if not any(s in l for s in skip)]) for n,x in enumerate(z[1])]
    with ThreadPoolExecutor(8) as p: return [x for part in p.map(one,B) for x in part]
if __name__=='__main__':
    lanes=[(1,0),(0,1),(-1,0),(0,-1)]
    for i,j in itertools.combinations(range(M),2):
        single=run([(i,j,[(s,1,0,x)]) for s in range(N) for x in range(-4,5)])
        fine=[c[0] for (_,_,c),r in single if not [l for l in r if 'carries' not in l and 'misses' not in l]]
        n=0; ex=None
        for k in (1,2,3,4):
            sets=[(i,j,[(s,*lanes[a],x) for a,(s,_,_,x) in enumerate(cs)]) for cs in itertools.combinations(fine,k)]
            if len(sets)>6000: print('   too many',k,len(sets)); break
            good=[x for x,r in run(sets) if not r] if sets else []
            if good: ex=(k,len(good),[(c[0],c[3]) for c in good[0][2]]); break
        print(f'slots {i},{j}: {len(fine)} blocks that clash with nothing;','works with (blocks, ways, first: segment,x)' if ex else 'NO glue works',ex or '',flush=True)
