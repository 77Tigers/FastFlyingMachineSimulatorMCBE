"""Two flyers of the same speed side by side in one file, so that `graph-construct explore` can let them take over each other's work.
join.py EXE A B OUTDIR [--best N] [--ticks 0,4,8] [--ahead -4,-2,0,2,4] [--minutes 2.5] [--skip 0]
B is some ticks further in its cycle, turned, mirrored and some blocks ahead. A place is good if every segment that is too heavy has a segment of the other flyer that could take over one of its jobs: it moves at the same ticks,
has blocks to spare, and is close to the one that the job is about. The N best places that the constructor's physics accepts are written, OUTDIR/NN.flyer and list.json, each way to turn B at most twice. --skip 0.8 leaves out the best 80 %, to see whether the place matters."""
import argparse, dataclasses, itertools, json, os, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from fastflyer import DIRECTIONS, Flyer, Kind
from fastflyer.research import simulate
LIMIT = 14

def later(path, ticks):
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'x.flyer'; simulate(Path(path).resolve(), out, ticks); return Flyer.load(out)

def turned(flyer, quarters, mirror):
    """Around the way it flies."""
    def point(p):
        x, y, z = p
        if mirror: z = -z
        for _ in range(quarters): y, z = -z, y
        return x, y, z
    out = Flyer(flyer.phase_x, flyer.phase_z, flyer.rng_state, flyer.push_limit); way = [DIRECTIONS.index(point(v)) for v in DIRECTIONS]
    has = {type(b.kind)(k) for k in set(b.kind for _, b in flyer.blocks()) for _, b in flyer.blocks() if b.kind == k and b.direction or k.name in ('PISTON', 'OBSERVER', 'ROD')}
    for pos, block in flyer.blocks(): out.set(point(pos), dataclasses.replace(block, direction=way[block.direction]) if block.kind in has else block)
    for pos, members in flyer._piston_blocks.items(): out.set_piston_blocks(point(pos), [point(p) for p in members])
    return out

class Engine:
    """A flyer with what the constructor knows about it. Blocks are (y, z, x)."""
    def __init__(self, exe, flyer):
        self.flyer = flyer
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'x.flyer'); flyer.save(path); ask = lambda what: subprocess.run([exe, what, path], capture_output=True, text=True, check=True).stdout
            text = ask('timing').splitlines(); world = json.loads(ask('world'))
        self.loads = json.loads(text[0][6:]); self.words = [tuple(s) for s in world['segments']]; n = len(self.loads)
        self.jobs = [(int(p[3]), int(p[1]), int(p[4])) for p in map(str.split, text) if p[0] == 'arrow']
        cells = [[c[2:] for c in world['cells'] if c[0] == s and c[1] == 'Glue'] for s in range(n)]
        # The constructor counts from another corner than the file.
        real = np.array([(p[1], p[2], p[0]) for p, b in flyer.blocks() if b.kind in (Kind.SLIME, Kind.HONEY)]); corner = real.min(0) - np.array([c for own in cells for c in own]).min(0)
        self.glue = [np.array(c) + corner for c in cells]; self.lanes = {(p[1], p[2]) for p, _ in flyer.blocks()}

def far(a, b, by):
    d = np.abs(a[:, None, :] - b[None, :, :] - by); return float((d[..., 0] + d[..., 1] + d[..., 2] / 2).min())

def needs(one, two):
    """(too many blocks, the one the job is about, who of the other flyer can do it) for all jobs of heavy segments."""
    for h, load in enumerate(one.loads):
        if load > LIMIT: yield load - LIMIT, [(v, s) for x, v, _ in one.jobs if x == h for s, w in enumerate(two.words) if w == one.words[h] and two.loads[s] < LIMIT]

def main():
    arg = argparse.ArgumentParser(); add = arg.add_argument; [add(n) for n in ('exe', 'a', 'b', 'out')]; numbers = lambda t: [int(x) for x in t.split(',')]
    add('--best', type=int, default=12); add('--ticks', type=numbers, default=[0, 4, 8]); add('--ahead', type=numbers, default=[-4, -2, 0, 2, 4]); add('--minutes', type=float, default=2.5); add('--skip', type=float, default=0.0); o = arg.parse_args()
    exe, end = os.path.abspath(o.exe), time.time() + 60 * o.minutes; os.makedirs(o.out, exist_ok=True); A = Engine(exe, later(o.a, 24)); places = []; engines = {}
    print('A', A.loads, flush=True)
    for ticks, turn, mirror in itertools.product(o.ticks, range(4), (False, True)):
        B = engines[ticks, turn, mirror] = Engine(exe, turned(later(o.b, 24 + ticks), turn, mirror))
        ask = [(more, [(True, v, s) for v, s in who]) for more, who in needs(A, B)] + [(more, [(False, v, s) for v, s in who]) for more, who in needs(B, A)]
        if any(not who for _, who in ask): continue  # nobody moves at the right ticks
        level = min(c[2] for g in A.glue for c in g) - min(c[2] for g in B.glue for c in g); la, lb = np.array(sorted(A.lanes)), np.array(sorted(B.lanes))
        for dy, dz in itertools.product(range(la[:, 0].min() - lb[:, 0].max() - 1, la[:, 0].max() - lb[:, 0].min() + 2), range(la[:, 1].min() - lb[:, 1].max() - 1, la[:, 1].max() - lb[:, 1].min() + 2)):
            if any((y + dy, z + dz) in A.lanes for y, z in B.lanes): continue  # never in the same lane: they would run into each other
            for ahead in o.ahead:
                by = np.array([dy, dz, level + ahead])
                price = sum(more * min(far(A.glue[v], B.glue[s], by) if mine else far(A.glue[s], B.glue[v], by) for mine, v, s in who) for more, who in ask)
                places.append((price, ticks, turn, mirror, dy, dz, ahead, level))
    places.sort(key=lambda p: p[0]); print(len(places), 'places, prices', [round(p[0], 1) for p in places[::max(1, len(places) // 8)]], flush=True); found, used = [], {}
    for price, ticks, turn, mirror, dy, dz, ahead, level in places[int(o.skip * len(places)):]:
        if len(found) >= o.best or time.time() > end: break
        if used.get((ticks, turn, mirror), 0) >= 2: continue
        a, b = A.flyer, engines[ticks, turn, mirror].flyer; both = Flyer(a.phase_x, a.phase_z, a.rng_state, a.push_limit); both.paste(a)
        shift = int(level) + ahead
        both.paste(b, (shift, dy, dz)); path = os.path.join(o.out, f'{len(found):02}.flyer'); both.save(path)
        said = subprocess.run([exe, 'timing', path], capture_output=True, text=True)
        if said.returncode or not said.stdout.startswith('loads'): os.remove(path); continue
        loads = json.loads(said.stdout.splitlines()[0][6:]); used[ticks, turn, mirror] = used.get((ticks, turn, mirror), 0) + 1
        found.append(dict(file=path, price=price, ticks=ticks, turn=turn, mirror=mirror, by=[dy, dz, ahead], loads=loads)); print(f'{len(found) - 1:2} price {price:.1f} ticks {ticks} turn {turn}{" mirrored" if mirror else ""} by {dy} {dz} {ahead}: {sum(max(0, l - LIMIT) for l in loads)} too many', flush=True)
    json.dump(found, open(os.path.join(o.out, 'list.json'), 'w'))
main()
