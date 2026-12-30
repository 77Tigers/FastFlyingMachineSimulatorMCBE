"""Random graphs like the ones one draws by hand: 4 to 8 segments, each moved by one or two others, any mix of pushes and pulls. Writes OUT/small_SPEED_I.t (their words are only there for the size).
usage: python small.py OUT GRAPHS"""
import sys,random
out,count=sys.argv[1],int(sys.argv[2])
for speed,m,c in (('2.5',2,8),('3.0',3,10),('3.33',4,12)):
    rng=random.Random(speed); k=0
    while k<count:
        n=rng.randint(4,8); A={}
        for v in range(n):
            near=[s for s in range(max(0,v-2),min(n,v+3)) if s!=v]
            for s in rng.sample(near,rng.choice([1,2,2])): A[v,s,rng.choice(['push','push','pull'])]=0
        for v in range(n):
            mine=[a for a in A if a[0]==v]
            for a in mine: A[a]=1
            for _ in range(m-len(mine)): A[rng.choice(mine)]+=1
        reach=lambda e: len(__import__('functools').reduce(lambda seen,_: seen|{b for a,b in e if a in seen},range(n),{0}))
        E=[(s,v) for v,s,_ in A]; back=lambda s,v,_k:(v,s,_k)
        if reach(E+[(b,a) for a,b in E])<n: continue
        w='10'*m+'0'*(c-2*m)
        open(f'{out}/small_{speed}_{k}.t','w',newline='\n').write(f'word {w}\n'*n+''.join(f'arrow {v} {how} {s} {q}\n' for (v,s,how),q in A.items())); k+=1
