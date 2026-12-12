import sys, os
os.environ.setdefault('USPATH', '[[1,1,-1],[1,2,-1],[0,2,-1],[-1,2,-1],[-2,2,-1],[-3,2,-1],[-3,1,-1]]')
sys.path.insert(0, '../../../../../tools')
from spacetime_contract import export
from unitS import build
d = build()
res = export(d, 'out_unitS', inputs={'TA': 3, 'TB': 3}, outputs=['P'], limit=14, samples='--samples' in sys.argv, name='unitS')
for k, v in res.items(): print(k, v[0]); print(v[1])
