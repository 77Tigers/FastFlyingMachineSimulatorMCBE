"""Where are the pistons of real flyers, next to where the estimate takes them to be? For every piston: how far the glue that it pushes or pulls is from the nearest glue of the segment that brings it, both as seen from the piston.
places.py EXE MOST_LEVEL MANY LOG.."""
import sys,os,re,subprocess,collections; sys.path.append('../../../../tools'); import graphs,next_step
from concurrent.futures import ThreadPoolExecutor
exe,cap,many=os.path.abspath(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); F=[]
for log in sys.argv[4:]:
    got=set(); R=sorted((r for r in graphs.rows_of(log) if r.get('loads') and r.get('flyer')),key=lambda r:next_step.level(r['loads']))
    for r in R:
        f=os.path.join(os.path.dirname(log),'flyers',r['flyer'])
        if next_step.level(r['loads'])<=cap and r.get('graph') not in got and os.path.exists(f) and len(got)<many: got.add(r.get('graph')); F.append(f)
def one(f): return subprocess.run([exe,'pistons',os.path.abspath(f)],capture_output=True,text=True).stdout
def nums(t): return {int(x) for x in re.findall(r'\d+',t)}
C=collections.Counter(); B=collections.Counter(); W=collections.Counter()
with ThreadPoolExecutor(12) as P: O=list(P.map(one,F))
for o in O:
    for block in re.split(r'\n(?=push |pull )',o)[1:]:
        L=block.split('\n'); kind,victim=L[0].split()[0],int(L[0].split()[1]); q=re.match(r'\s+fires (\S+) contact (-?\d+) carry (\[.*\]) wait',L[1])
        if not q or ':' in q[1]and False: continue
        contact=int(q[2]); by={s for s in nums(q[3]) if s!=victim}; near={}
        for l in L[1:]:
            a=re.match(r'\s+(Glue|Solid|Slick)\((\d+)\) at \S+ \S+ x -?\d+, (true|false) (-?\d+) carries \{([^}]*)\}',l)
            if a and int(a[2]) in by and a[5].strip(): near.setdefault(int(a[2]),[]).append((a[1],a[3]=='true',int(a[4])))
        C[kind,contact]+=1
        for s,v in near.items():
            B[kind,tuple(sorted({d for _,_,d in v}))]+=1; W[kind,contact,min((d for _,_,d in v),key=lambda d:abs(contact-d))]+=1
print(len(F),'flyers'); 
for name,D in (('contact (1 or -2, -3: no blocks between)',C),('where glue carries it',B),('contact, nearest carrying glue',W)):
    for k in ('push','pull'):
        n=sum(v for a,v in D.items() if a[0]==k); print(name,k,' '.join(f"{a[1:] if len(a)>2 else a[1]}:{100*v/n:.0f}%" for a,v in D.most_common() if a[0]==k and v/n>.015))
