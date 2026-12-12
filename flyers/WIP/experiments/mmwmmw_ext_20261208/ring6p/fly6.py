"""Export a routed ring pickle (rip6.py) as flyers for every start slot and measure them in the simulator.
python fly6.py PKL LIMIT [ticks]"""
import sys, pickle, pathlib, subprocess
from rec6 import ROOT
import rec6
EXE = ROOT / 'target' / 'release' / 'fastflyer-research'
d = pickle.load(open(sys.argv[1], 'rb')); lim = int(sys.argv[2]); ticks = sys.argv[3] if len(sys.argv) > 3 else '600'
out = pathlib.Path('out_fly'); out.mkdir(exist_ok=True)
for t in range(6):
    fp = out / f'{pathlib.Path(sys.argv[1]).stem}_L{lim}_s{t}.flyer'; d.to_flyer(t, limit=lim).save(fp)
    r = subprocess.run([str(EXE), 'measure', str(fp), ticks], capture_output=True, text=True)
    print('sim', t, ' '.join(w for w in r.stdout.split() if w.startswith(('distance', 'extension_failures', 'movement'))), r.stderr[:200], flush=True)
