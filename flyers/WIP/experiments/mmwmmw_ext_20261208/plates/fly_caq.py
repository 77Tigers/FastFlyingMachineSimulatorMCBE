"""Closed Unit AQ (P, Q, T1, T4 drive each other): build a routed pick, export flyers for every start slot and
measure them in the simulator.   python fly_caq.py PICK [ticks]   (D6MODE=aq + the D6MATS / D6ROD of the routing)"""
import os, sys, json, pickle, pathlib, subprocess, importlib
os.environ.setdefault('D6MODE', 'aq')
from d6s import *
ROOT = pathlib.Path(__file__).resolve().parents[5]
EXE = ROOT / 'target' / 'release' / 'fastflyer-research'
def design(pick):
    mods = importlib.import_module(pick).MODS
    if os.path.exists(f'{pick}_sol.json'): added = json.load(open(f'{pick}_sol.json'))
    else: added = pickle.load(open(f'{pick}_seq.pkl', 'rb'))['added']
    A = build(mods); d = A.d
    for b, cs in added.items():
        for c in cs: d.bodies[b].cells[tuple(c)] = ('G',)
    return d
if __name__ == '__main__':
    pick = sys.argv[1]; ticks = sys.argv[2] if len(sys.argv) > 2 else '600'
    d = design(pick); e = d.check(); print('checker errors', len(e), e[:3]); mx = d.report()
    out = pathlib.Path('out_caq'); out.mkdir(exist_ok=True)
    for t in range(6):
        fp = out / f'{pick}_L{mx}_s{t}.flyer'; d.to_flyer(t, limit=mx).save(fp)
        r = subprocess.run([str(EXE), 'measure', str(fp), ticks], capture_output=True, text=True)
        print('sim', t, ' '.join(w for w in r.stdout.split() if w.startswith(('distance', 'extension_failures', 'movement'))), flush=True)
