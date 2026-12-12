import sys
sys.path.insert(0, '../../../../../tools')
from spacetime_contract import export
from unitH2 import build
d = build()
res = export(d, 'out_unitH2', inputs={"H1": 10, "H2": 10}, outputs=['P'], limit=10,
             samples='--samples' in sys.argv, name="unitH2")
for k, v in res.items(): print(k, v[0]); print(v[1])
