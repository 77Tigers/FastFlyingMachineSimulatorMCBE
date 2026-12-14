"""Convert a tools/spacetime.py (6-slot) design to a tools/ticktime.py design with T = 12 ticks (slot s = ticks 2s,
2s+1).  Used to validate ticktime against banked 3.333 flyers: check() must be clean and to_flyer(g) at every tick
(odd ones are mid-move) must fly in the simulator.   python from_slots.py PKL [LIMIT]"""
import sys, pickle, pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'flyers/WIP/experiments/mmwmmw_ext_20261208/ptp'))
sys.path.insert(0, str(ROOT / 'flyers/WIP/experiments/mmwmmw_ext_20261208/ptower'))
import spacetime, ticktime

def convert(d6):
    d = ticktime.Design(T=12, cycle_dx=d6.dx)
    for b in d6.bodies.values():
        w = [False] * 12
        for s in range(6): w[2 * s] = bool(b.word[s])
        B = d.body(b.name, w, b.mat); B.cells = dict(b.cells)
    for p in d6.instantiate():
        mv = [2 * s for s in range(6) if not p.frozen(s)]
        d.piston(p.name, p.sticky, 2 * p.f, p.pf, p.victim, mv)
    return d

if __name__ == '__main__':
    d6 = pickle.load(open(sys.argv[1], 'rb')); lim = int(sys.argv[2]) if len(sys.argv) > 2 else 19
    d = convert(d6)
    e = d.check(); print('tick errors', len(e), e[:6]); d.report()
    exe = ROOT / 'target' / 'release' / 'fastflyer-research'
    out = pathlib.Path('out'); out.mkdir(exist_ok=True)
    for g in range(12):
        fp = out / f'val12_g{g}.flyer'; d.to_flyer(g, limit=lim).save(fp)
        r = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
        print('g', g, ' '.join(w for w in r.stdout.split() if w.startswith(('distance', 'extension_failures'))), r.stderr[:150])
