"""How much of a difference in `expected` is left after short and after long builds? The same graphs; selected ones, so only the comparison between the columns counts."""
import sys; sys.argv=['look.py','out/effort_d.pkl']
from look import *
b=lambda x:add(x['load']+.5*x['power']-x['red']+.5*x['torn'])-2.2
raw=lambda v,lo,hi:[y for s,y in v if lo<=s<hi]
for k in ('4/12','3/10','5/14','4/13'):
    for lo,hi in ((1000,5000),(5000,2e4),(2e4,9e4),(9e4,2e5),(2e5,9e9)):
        q=[(b(g['said']),np.median(raw(g['short']+g['long'],lo,hi))) for g in S[k] if raw(g['short']+g['long'],lo,hi)]
        if len(q)>=12:
            e,y=np.array(q).T; B=np.polyfit(e,y,1)[0]; rng=np.random.default_rng(0); bs=[np.polyfit(e[i],y[i],1)[0] for i in (rng.integers(0,len(e),len(e)) for _ in range(300))]
            print(f'{k} steps {lo:.0f}-{hi:.0f}: {len(q)} graphs, per PL expected {B:.2f} +- {np.std(bs):.2f} built, expected {e.mean():.2f} built {y.mean():.2f}, spread of built {y.std():.2f}')
    both=[(np.median(raw(g['short'],1000,2e4)),np.median([y for _,y in g['long']]),b(g['said'])) for g in S[k] if raw(g['short'],1000,2e4)]
    if len(both)>=12: a=np.array(both); print(f'  {k} same {len(a)} graphs: short {a[:,0].mean():.2f} (spread {a[:,0].std():.2f}) long {a[:,1].mean():.2f} (spread {a[:,1].std():.2f}); slope on expected: short {np.polyfit(a[:,2],a[:,0],1)[0]:.2f} long {np.polyfit(a[:,2],a[:,1],1)[0]:.2f}')
