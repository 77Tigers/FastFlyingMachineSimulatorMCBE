"""What does a block further really cost? Built minus said load (within its flyer) by how much longer the estimate makes a segment: long.py EXE LEVEL LOG.."""
import sys,os,collections,numpy as np
sys.path.append('../../../../tools'); import graphs,next_step,judge_estimate as J
exe=sys.argv[1]; cap=float(sys.argv[2]); best={}
for f in sys.argv[3:]:
    for r in graphs.rows_of(f):
        if r.get('loads') and r.get('text') and len(graphs.parse(r['text'])[0])==len(r['loads']):
            y=next_step.level(r['loads'])
            if y<best.get(r['text'],(cap,))[0]: best[r['text']]=(y,r['loads'],f"{r.get('moves')}/{r.get('cycle')}")
T=list(best); D=collections.defaultdict(lambda:collections.defaultdict(list))
for t,s in zip(T,J.ask(exe,T,8)):
    if J.expected(s) is None: continue
    d=np.array(best[t][1])-np.array(s['loads']); d=d-np.median(d)
    for i,x in enumerate(s['extra']): D[best[t][2]][min(x,6)].append((d[i],s['loads'][i]-np.median(s['loads'])))
for k in sorted(D): print(k.ljust(6),' '.join(f'{x}: {np.mean([a[0] for a in v]):+.1f} (said {np.mean([a[1] for a in v]):+.1f}, {len(v)})' for x,v in sorted(D[k].items()) if len(v)>7))
