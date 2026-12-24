"""A graph of whole segments at 3.33 bps (three words of 4 moves in a row) that should fit under a push limit, by prices in thirds of a block.
graph_program.py EXE OUT.t PL LEVELS REACH MOST SHARE SECONDS SEED PRICES EXTRA PULLS ARM LEAST [least]
PRICES: a segment that is pushed 0,1,2,3,4 times; REACH: longest one, a block costs 1 (2 for a segment that is only pushed), EXTRA more from 3 on; MOST and
LEAST segments; SHARE: pistons per extra power block, 0: power is in the price; PULLS: fewest pushes of a segment; ARM: price of a pull for the one that brings
it; least: as few segments as it can. OUT.t is a timing for `graph-construct build`. NOTES.md says how it did."""
import sys,json,subprocess,collections,math,itertools; from ortools.sat.python import cp_model
a=sys.argv[:1]+sys.argv[3:]; EXE,OUT=sys.argv[1:3]; PL,LV,LM,MOST,SHARE=map(int,a[1:6]); TIME=float(a[6]); SEED=int(a[7]); SR=4; COST=list(map(int,a[8].split(','))); EX=int(a[9]); MIN=int(a[10])
d=json.loads(subprocess.run([EXE,'options','4','12','1','even'],capture_output=True,text=True).stdout)
W=d['words']; use=[w for w in range(6) if W[w] in ('m.m.m.m.....','....m.m.m.m.','m.m.....m.m.')]; T={w:[t for t in range(12) if W[w][t]=='m'] for w in use}
opt=collections.defaultdict(list)
for o in d['options']:
    if o['x'] in use and o['y'] in use: opt[o['y'],o['t'],o['kind']].append(o)
sets={}
for w in use:
    out=[]
    for s in itertools.product(*[[(k,o) for k in ('push','pull') for o in opt[w,t,k]] for t in T[w]]):
        ps={t for t,(k,o) in zip(T[w],s) if k=='push'}
        if len(ps)>=MIN and all(k=='pull' and o['power'] or k=='push' and (len(ps)==1 and o['power'] or len(ps)>1 and o['own'] is not None and set(o['own'])<=ps) for k,o in s):
            out.append(([o for k,o in s],COST[len(ps)]+SR*max(0,len({(o['x'],k) for k,o in s})-2),collections.Counter(r for k,o in s for r in o['byY']),[o for k,o in s if k=='pull'],len(ps)))
    sets[w]=out
G=[(w,x,L) for w in use for L in range(LM+1) for x in range(LV-L)]; U=3; SR=4; PO=int(a[11]); LOW=int(a[12]); reach=lambda L,p=3:(U if p<4 else 6)*L+(L>=3)*EX
M=cp_model.CpModel(); V=lambda ub=MOST:M.new_int_var(0,ub,'')
n={(g,i):V() for g in G for i in range(len(sets[g[0]])) if sets[g[0]][i][1]+reach(g[2],sets[g[0]][i][4])<=PL*U}
tot=sum(n.values()); M.add(tot<=MOST); M.add(tot>=LOW); M.add(sum(v for (g,i),v in n.items() if g[1]==0)>=1)
byword=collections.defaultdict(list)
for g in G: byword[g[0]].append(g)
rides=collections.defaultdict(list); arms=collections.defaultdict(list); power=collections.defaultdict(list); dem=collections.defaultdict(list); pw=collections.defaultdict(list); flow=[]
for (g,i),v in n.items():
    w,x,L=g; groups=collections.defaultdict(list)
    for o in sets[w][i][0]: groups[o['x'],o['kind']].append(o)
    for (z,kind),os in groups.items():
        src=[]
        for h in byword[z]:
            if all(h[1]+h[2]>=x-o['ahead'] and h[1]<=x+L-o['ahead'] for o in os):
                u=V(); src.append(u); flow.append((os,(g,i),h,u)); arms[h].append(u*(len(os) if kind=='pull' else 0))
                for o in os:
                    for r in o['byX']: rides[h,r].append(u)
        M.add(sum(src)==v)
if SHARE:
  for (g,_),vs in pw.items():
    o=vs[0][1]; w,x,L=g; src=[]
    for z in {p['z'] for p in o['power'] if p['z'] in use}:
        for h in byword[z]:
            if any(p['z']==z and h[1]+h[2]>=x+p['ahead']-1 and h[1]<=x+L+p['ahead']+1 for p in o['power']):
                u=V(); src.append(u); power[h].append(u)
    M.add(SHARE*sum(src)>=sum(v for v,_ in vs))
for g in G:
    for t in T[g[0]]:
        M.add(sum(n[g,i]*(U*PL-c-reach(g[2],p)-U*own[t]) for i,(os,c,own,al,p) in enumerate(sets[g[0]]) if (g,i) in n)>=U*sum(rides[g,t])+PO*sum(arms[g]))
if a[13:]: M.minimize(tot)
s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=TIME; s.parameters.num_workers=5; s.parameters.random_seed=SEED
st=s.solve(M); print('PL',PL,s.status_name(st),f'{s.wall_time:.0f} s','segments',s.objective_value if st in (2,4) else '',"at least",s.best_objective_bound,flush=True)
if st in (2,4):
    segs=[(g,i) for (g,i),v in n.items() for _ in range(s.value(v))]; of=collections.defaultdict(list)
    for k,(g,i) in enumerate(segs): of[g,i].append(k)
    N=cp_model.CpModel(); over=N.new_int_var(0,60,''); load=collections.defaultdict(list); arm=collections.defaultdict(list); arrow={}
    byg=collections.defaultdict(list)
    for os,gi,h,u in flow:
        byg[gi,os[0]['x'],os[0]['kind']]+=[(os,h)]*s.value(u)
    for (gi,z,kind),L0 in byg.items():
        vs=of[gi]; sel={(v,j):N.new_bool_var('') for v in vs for j in range(len(L0))}
        for v in vs: N.add_exactly_one(sel[v,j] for j in range(len(L0)))
        for j,(os,h) in enumerate(L0):
            N.add_exactly_one(sel[v,j] for v in vs)
            for v in vs:
                cs=[k for k,(gg,_) in enumerate(segs) if gg==h and k!=v]; q=[N.new_bool_var('') for _ in cs]; N.add(sum(q)==sel[v,j])
                for c,b in zip(cs,q):
                    arrow[v,kind,c,len(os),j]=b
                    for o in os:
                        if kind=='pull': arm[c].append(b)
                        for r in o['byX']: load[c,r].append(b)
    for k,(g,i) in enumerate(segs):
        for t in T[g[0]]: N.add(U*sum(load[k,t])+PO*sum(arm[k])<=U*PL-sets[g[0]][i][1]-reach(g[2],sets[g[0]][i][4])-U*sets[g[0]][i][2][t]+over)
    N.minimize(over)
    q=cp_model.CpSolver(); q.parameters.max_time_in_seconds=15; q.parameters.num_workers=8; q.parameters.random_seed=SEED; e=q.solve(N)
    print('dealt',q.status_name(e),'over by thirds',q.value(over) if e in (2,4) else '','segments',len(segs))
    if e in (2,4):
        ar=sorted({(v,k,c,m) for (v,k,c,m,j),b in arrow.items() if q.value(b)})
        for k,(g,i) in enumerate(segs): print(k,W[g[0]],'place',g[1],'long',g[2],'|',' '.join(f'{kk} {c} x{m}' for v,kk,c,m in ar if v==k))
        open(OUT,'w',newline='\n').write(''.join('word '+W[g[0]].replace('.','0').replace('m','1')+'\n' for g,i in segs)+''.join(f'arrow {v} {k} {c} {m}\n' for v,k,c,m in ar))
