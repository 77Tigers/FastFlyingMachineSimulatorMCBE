import sys
sys.path.insert(0, '../../../../../tools')
from spacetime_contract import export
from unitH import build
d = build()
res = export(d, 'out_unitH', inputs={'H1': 8, 'H2': 8}, outputs=['P'], limit=13,
             samples='--samples' in sys.argv, name='unitH')
for k, v in res.items(): print(k, v[0]); print(v[1])
