"""The same pistons in the estimate and in the flyer: by how much is the glue that it acts on further ahead of the glue that brings the piston than the estimate says? match.py EXE MOST_LEVEL MANY LOG.."""
import sys,os,re,subprocess,collections,json; sys.path.append('../../../../tools'); import graphs,next_step
from concurrent.futures import ThreadPoolExecutor
exe,cap,many=os.path.abspath(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); F=[]
for log in sys.argv[4:]:
    got=set()
    for r in sorted((r for r in graphs.rows_of(log) if r.get('loads') and r.get('flyer')),key=lambda r:next_step.level(r['loads'])):
        f=os.path.join(os.path.dirname(log),'flyers',r['flyer'])
        if next_step.level(r['loads'])<=cap and r['text'] not in got and os.path.exists(f) and len(got)<many: got.add(r['text']); F.append(f)
def one(f):
    g,_=graphs.look(exe,f); c=len(g[0][0]); t='\n'.join([f"graph {len(g[0])} {g[0][0].count('1')} {c}",*[l for l in graphs.text(g).splitlines() if l.startswith('arrow')],'words '+' '.join(g[0])])+'\n'
    said={}
    for l in subprocess.run([exe,'estimate','--why'],input=t,capture_output=True,text=True).stdout.splitlines():
        a=re.match(r'(push|pull) (\d+) at\s+(\d+), by \[(\d+), (\d+)[^\]]*\]: Way \{ bump: false.*lead: (\d+), contact: (-?\d+).*glue: \[(.*?)\], rides',l)
        if a:
            n=re.findall(r'segment: 1, side: \w+, dx: (-?\d+)',a[8])
            if n:
                v,z,lead=int(a[2]),int(a[5]),int(a[6]); start=(int(a[3])-lead)%c+c; made=lambda w:sum(g[0][w][t%c]=='1' for t in range(start))  # both taken back to tick 0, as in the flyer
                said[a[1],v,z,int(a[3])%c]=(int(a[7])-made(v)+made(z),[int(x) for x in n])
    real={}
    o=subprocess.run([exe,'pistons',os.path.abspath(f)],capture_output=True,text=True).stdout
    for block in re.split(r'\n(?=push |pull )',o)[1:]:
        L=block.split('\n'); kind,v=L[0].split()[0],int(L[0].split()[1]); atoms=[a for l in L if (a:=re.match(r'\s+Glue\((\d+)\) at \S+ \S+ x -?\d+, (true|false) (-?\d+) carries \{([^}]*)\}',l))]
        roles=[q for l in L if (q:=re.match(r'\s+fires (\d+)(?::(\d+))? contact (-?\d+) carry \[(.*)\] wait',l))]
        for q in roles[:1]:
            hit=(int(q[1])+(2+int(q[2] or 0) if kind=='pull' else 0))%c
            for a in atoms:
                if int(a[1])!=v and a[4].strip(): real.setdefault((kind,v,int(a[1]),hit),[]).append((int(q[3]),int(a[3])))
    return [(k[0],said[k],real[k]) for k in said if k in real]
with ThreadPoolExecutor(12) as P: O=[x for o in P.map(one,F) for x in o]
D=collections.defaultdict(collections.Counter)
for kind,(c,dx),m in O:
    a=max(c-d for d in dx) ; b=[x-d for x,d in m]; D[kind][min((y-a for y in b),key=abs)]+=1
print(len(F),'flyers',len(O),'pistons in both'); 
for k,v in D.items(): n=sum(v.values()); print(k,'further ahead than said by:',' '.join(f'{d:+}: {100*c/n:.0f}%' for d,c in sorted(v.items())))
