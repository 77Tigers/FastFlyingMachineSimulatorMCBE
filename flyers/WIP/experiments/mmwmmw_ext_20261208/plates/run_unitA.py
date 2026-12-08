import sys
sys.path.insert(0, '../../../../../tools')
from spacetime_contract import export
from unitA import build
d = build()
res = export(d, 'out_unitA', inputs={'TA': 8, 'TB': 8}, outputs=['P'], limit=9, samples='--samples' in sys.argv, name='unitA')
for k, v in res.items(): print(k, v[0]); print(v[1])
