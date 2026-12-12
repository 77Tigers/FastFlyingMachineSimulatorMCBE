"""Pusher-pool step in the real simulator (NOTES 12-10 07:19): a slime plus (centre, four contacts) with an RB behind
the centre, and two free pushers A (+y lane) and B (-y lane) behind the contacts, both beside the RB.  Expected for
every tick order: one pusher fires, X moves +1 and drags the other (the contact sticks to it), which fires at the
next slot start; X moves twice.  usage: python pooltest.py [TICKS] (prints X's centre and both pushers per tick
for 8 RNG seeds)"""
import sys, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind
from fastflyer.research import simulate

T = int(sys.argv[1]) if len(sys.argv) > 1 else 6
tmp = pathlib.Path(tempfile.mkdtemp())
SEEDS = [int(s) for s in sys.argv[2].split(",")] if len(sys.argv) > 2 else range(8)
for seed in SEEDS:
    f = Flyer(rng_state=seed * 0x9E3779B97F4A7C15 % 2**64, push_limit=12)
    base = (20, 20, 20)
    add = lambda d, b: f.set((base[0] + d[0], base[1] + d[1], base[2] + d[2]), b)
    for d in [(0, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]: add(d, Block(Kind.SLIME))
    add((-1, 0, 0), Block(Kind.REDSTONE_BLOCK))
    add((-1, 1, 0), Block.piston(0)); add((-1, -1, 0), Block.piston(0))
    src = tmp / f's{seed}.flyer'; f.save(src)
    row = []
    for t in range(1, T + 1):
        dst = tmp / f"d{seed}_{t}.flyer"; simulate(src, dst, 1); g = Flyer.load(dst); src = dst
        sl = sorted(p for p, b in g.blocks() if b.kind == Kind.SLIME)
        ps = sorted((p, b.state) for p, b in g.blocks() if b.kind == Kind.PISTON)
        cx = min(p[0] for p in sl)
        row.append(f't{t}: X@{cx} P{[(p[0] - cx, p[1] - sl[0][1], s) for p, s in ps]}')
    print(f'seed {seed}:', ' | '.join(row))
