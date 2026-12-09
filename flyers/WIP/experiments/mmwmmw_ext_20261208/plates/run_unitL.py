"""Contract check of Unit L (unitL2.py anchors + a routed solution): python run_unitL.py SOL.json OUT LIMIT [--samples]"""
import sys, json
sys.path.insert(0, '../../../../../tools')
from spacetime_contract import export
from unitL2 import base, SPEC
d = base(SPEC)
for b, cs in json.load(open(sys.argv[1])).items():
    for c in cs: d.bodies[b].cells[tuple(c)] = ('G',)
print(len(d.check()), 'checker errors'); mx = d.report()
res = export(d, sys.argv[2], inputs={'T4': 7, 'T1': 7}, outputs=['X', 'Y'], limit=int(sys.argv[3]), samples='--samples' in sys.argv, name='unitL')
for k, v in res.items(): print(k, v[0]); print(v[1])
