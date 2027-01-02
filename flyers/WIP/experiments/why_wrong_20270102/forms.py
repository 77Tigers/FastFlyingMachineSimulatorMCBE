"""Variants of `expected` with the glue split by reason, on all sets of builds (out/fit.pkl, made by fit.py with the debug program)"""
import sys,pickle; sys.path.insert(0,'../estimate_timings_20270102'); import numpy as np, os
here=os.getcwd(); os.chdir('../estimate_timings_20270102'); import variants as V; os.chdir(here)
V.D=pickle.load(open('out/fit.pkl','rb')); V.Y={k:V.rank([x[1] for x in v[1]]) for k,v in V.D.items()}
b=V.base
if __name__=='__main__':
    V.show('now',b)
    for a in (.25,.5,.75,1,1.25): V.show(f'way to power -{a}',lambda x:b(x)-a*x['far'])
    for a in (.25,.5,1): V.show(f'no way, power for others -{a}',lambda x:b(x)-x['far']-a*x['power'])
    for a in (.25,.5): V.show(f'no way, power for others +{a}',lambda x:b(x)-x['far']+a*x['power'])
    for n in ('row','hold','longer','apart','red'):
        for a in (-.4,.4): V.show(f'{n} {a:+}',lambda x:b(x)+a*x[n])
