"""Export a routed w3 pick as an extension contract (towers W01 / W23 / W45 prescribed, plates P / Q / R output) and
run it.   python run_w3.py PICK OUT [--samples]   (W3LAY / W3MATS must match the routing run; caps = model loads)"""
import os, sys, pickle, importlib, json, io, contextlib
sys.path.insert(0, __import__("os").getcwd())
from w3j import build
from w3 import *
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime_contract import export
def design(pick):
    mods = importlib.import_module(pick).MODS
    added = json.load(open(f'{pick}_sol.json')) if os.path.exists(f'{pick}_sol.json') else pickle.load(open(f'{pick}_seq.pkl', 'rb'))['added']
    d = build(mods).d
    for b, cs in added.items():
        for c in cs: d.bodies[b].cells[tuple(c)] = ('G',)
    return d
if __name__ == '__main__':
    d = design(sys.argv[1]); print('errors', d.check()); d.report()
    L = d.loads(); cap = {b: max(sum(v[:3]) for k, v in L.items() if k[0] == b) for b in ('W01', 'W23', 'W45')}
    lim = int(os.environ.get('W3LIM', 0)) or max(sum(v[:3]) for v in L.values())
    print('input caps', cap, 'limit', lim)
    res = export(d, sys.argv[2], inputs=cap, outputs=['P', 'Q', 'R'], limit=lim, samples='--samples' in sys.argv, name=sys.argv[1])
    for k, v in res.items(): print(k, v[0]); print(v[1])
