"""Symmetric Unit AQ (aq3.py pipeline, D6MODE=aq): export a routed pick as an extension contract and run it.
   python run_aq3.py PICK OUT [--samples]
   n4_17: D6MATS='{"T4": "H"}' D6ROD=line TCAP=14 python run_aq3.py d6pickaqa1 out_aqa1 --samples"""
import os, sys, pickle, importlib, json
os.environ['D6MODE'] = 'aq'  # D6MATS / D6ROD must match the routing run
sys.path.insert(0, '../../../../../tools')
from d6s import *
from spacetime_contract import export
def design(pick):
    mods = importlib.import_module(pick).MODS
    if os.path.exists(f'{pick}_sol.json'):
        added = json.load(open(f'{pick}_sol.json'))
    else:
        added = pickle.load(open(f'{pick}_seq.pkl', 'rb'))['added']
    A = build(mods); d = A.d
    for b, cs in added.items():
        cs = [tuple(c) for c in cs]
        for c in cs: d.bodies[b].cells[c] = ('G',)
    return d
if __name__ == '__main__':
    d = design(sys.argv[1]); print('errors', d.check()); d.report()
    res = export(d, sys.argv[2], inputs={'T1': int(os.environ.get('TCAP', '18')), 'T4': int(os.environ.get('TCAP', '18'))}, outputs=['P', 'Q'], limit=30,
                 samples='--samples' in sys.argv, name=sys.argv[1])
    for k, v in res.items(): print(k, v[0]); print(v[1])
