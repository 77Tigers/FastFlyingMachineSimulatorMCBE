import sys,pickle,random,re; sys.path.insert(0,'target/big/fly'); from row import *
good=pickle.load(open('target/big/fly/good.pkl','rb')); random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1)
T='\n'.join('word '+w for w in W)+'\n'+''.join(f'arrow {v} push {(v+2)%5} 3\n' for v in range(5))+'fixed 0\n'
open('target/big/fly/ring.t','w',newline='\n').write(T)
def combo(i,n):
    rng=random.Random(i)
    while True:
        c=[rng.choice(good[q]) for q in range(3)]; cells=sum((list(w[1]) for w in c),[])
        if len({w[1][0][2:4] for w in c})==3 and len(set(x[2:] for x in cells))==len(cells): break
    r=real(check(cells,f'c{i}'))
    return i,cells,r
with ThreadPoolExecutor(8) as p: R=[x for x in p.map(lambda i:combo(i,0),range(400)) if not x[2]]
print(len(R),'of 400 combinations have no problem')
def build(x):
    i,cells,_=x; out=f'target/big/fly/f{i}.flyer'
    s=subprocess.run([X,'build','--timing','target/big/fly/ring.t','--from',f'target/big/fly/c{i}.txt','--steps','3000','--seed',str(i),'--builders','1','-o',out],capture_output=True,text=True)
    return i,(s.stdout+s.stderr).strip()[:260]
with ThreadPoolExecutor(8) as p: B=list(p.map(build,R[:48]))
print(collections.Counter(re.sub(r'[\d.]+','#',b)[:70] for _,b in B).most_common(5))
for i,b in B:
    if '(0 problems)' in b: print(i,b[:200])
