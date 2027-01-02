"""Which sorts of segments does the estimate get wrong? Built minus said load per (pushes, pulls, segments that pull), within a flyer (the middle of its segments taken off) and as it is. classes.py EXE LOG.."""
import sys,os,collections,numpy as np
sys.path.append('../../../../tools'); import graphs,next_step,judge_estimate as J
exe=sys.argv[1]; best={}
for f in sys.argv[2:]:
    for r in graphs.rows_of(f):
        if not r.get('loads') or not r.get('text') or len(r['loads'])!=len(graphs.parse(r['text'])[0]): continue
        y=next_step.level(r['loads']); b=best.get(r['text'])
        if not b or y<b[0]: best[r['text']]=(y,r['loads'],r['moves'],r['cycle'])
T=list(best); S=J.ask(exe,T,8); D=collections.defaultdict(lambda:collections.defaultdict(list))
for t,s in zip(T,S):
    if J.expected(s) is None: continue
    y,loads,m,c=best[t]; g=graphs.parse(t); d=np.array(loads)-np.array(s['loads']); top=max(loads)
    for i in range(len(loads)):
        own=[(k,v) for k,v in g[1].items() if k[0]==i]; p=sum(v for k,v in own if k[1]=='push'); q=[v for k,v in own if k[1]=='pull']
        D[m,c][p,sum(q),len(q)].append((d[i],d[i]-np.median(d),loads[i]>=top-1))
for k in sorted(D):
    if sum(map(len,D[k].values()))<300: continue
    print(f'{k[0]}/{k[1]}',' '.join(f'{a}+{b}{"/"+str(n) if n>1 else ""}:{np.mean([x[1] for x in v]):+.1f}({len(v)})' for (a,b,n),v in sorted(D[k].items()) if len(v)>=20 and a+b==k[0]))
