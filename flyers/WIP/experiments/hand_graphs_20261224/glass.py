"""Replaces glue by glass, one block at a time, and tests with the simulator (80 cases): glass is taken along by the glue beside it and pushes on what is in front, but
does not stick to pistons or to other segments. glass.py FLYER OUT_DIR [KIND]    KIND: GLASS (default) or GLAZED_TERRACOTTA. Then it puts all that worked together."""
import csv, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Kind
path, out = sys.argv[1], Path(sys.argv[2]); kind = Kind[sys.argv[3] if len(sys.argv) > 3 else 'GLASS']; out.mkdir(parents=True, exist_ok=True)
exe = str(ROOT / 'target/release/fastflyer-research.exe')
def test(cells, name, ticks=10000):
    f = Flyer.load(path)
    for c in cells: f.set(c, replace(f.get(c), kind=kind))
    p = out / f'{name}.flyer'; f.save(p)
    subprocess.run([exe, 'samples', str(p), '--distance', str(int(speed * ticks) - 3), '--out', str(p) + '.csv', '--ticks', str(ticks), '--jobs', '2'], capture_output=True)
    rows = list(csv.DictReader(open(str(p) + '.csv'))); os.remove(str(p) + '.csv')
    return all(r['pass'] == 'true' for r in rows), max(int(r['max_successful_action']) for r in rows)
speed = 0.32
glue = [c for c, b in Flyer.load(path).blocks() if b.kind in (Kind.SLIME, Kind.HONEY)]
print('before:', test([], 'before'), len(glue), 'glue')
with ThreadPoolExecutor(8) as pool: got = list(pool.map(lambda i: test([glue[i]], f'one{i}', 1000), range(len(glue))))
good = [c for c, g in zip(glue, got) if g[0]]
print(len(good), 'can be glass:', *(f'{c}:{g[1]}' for c, g in zip(glue, got) if g[0]))
kept = []
for c in good:
    ok, pl = test(kept + [c], 'more', 1000)
    if ok: kept.append(c)
print(len(kept), 'together:', kept, test(kept, 'all'))
for i in range(len(glue)): os.remove(out / f'one{i}.flyer')
