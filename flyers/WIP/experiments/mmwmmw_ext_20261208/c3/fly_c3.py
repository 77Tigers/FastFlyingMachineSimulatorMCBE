"""Closed c3 machine: build a routed pick, export a flyer for every start slot and measure it in the simulator.
   python fly_c3.py PICK [ticks]   (C3LAY / C3MATS of the routing run)"""
import os, sys, json, pickle, pathlib, subprocess, importlib
sys.path.insert(0, os.getcwd())
from c3 import *
ROOT = pathlib.Path(__file__).resolve().parents[5]
EXE = ROOT / 'target' / 'release' / 'fastflyer-research'
def design(pick):
    mods = importlib.import_module(pick).MODS
    added = json.load(open(f'{pick}_sol.json')) if os.path.exists(f'{pick}_sol.json') else pickle.load(open(f'{pick}_seq.pkl', 'rb'))['added']
    d = build(mods).d
    for b, cs in added.items():
        for c in cs: d.bodies[b].cells[tuple(c)] = ('G',)
    return d
if __name__ == '__main__':
    pick = sys.argv[1]; ticks = sys.argv[2] if len(sys.argv) > 2 else '600'
    d = design(pick); e = d.check(); print('checker errors', len(e), e[:3]); mx = d.report()
    out = pathlib.Path('out_fly'); out.mkdir(exist_ok=True)
    for t in range(6):
        fp = out / f'{pick}_L{mx}_s{t}.flyer'; d.to_flyer(t, limit=mx).save(fp)
        r = subprocess.run([str(EXE), 'measure', str(fp), ticks], capture_output=True, text=True)
        print('sim', t, ' '.join(w for w in r.stdout.split() if w.startswith(('distance', 'extension_failures', 'movement'))), flush=True)
