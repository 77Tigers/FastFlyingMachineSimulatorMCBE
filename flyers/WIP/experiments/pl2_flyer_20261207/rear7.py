"""Odd-parity PL2 rear (L = 7) in the real simulator, forward support injected.

Rows (y, z): r = (2,1), c = (3,1), s = (3,2), t = (2,2), u = (3,3).
Period time tau (sim tick n = tau + 2); rear x = a at tau = 0.
  Z  (a, r)  +X plain     fires 0 (level, rho), pushes [Q, P]; pulled by Q at 5.
  Q, P  (a+1.., r)        Q -X sticky fires 3 (O -> T), pulls Z at 5.
  rho (a, c) redstone     pulled by K at 1 (K at a+2, fired -1).
  Y' (a, s)  +X plain     arrives -1 (glued to g_Y, pulled by W), fires 1, pushes [O, P_Y].
  O  (a+2, s) observer -Y  moved at 1, fires 3 into T (a+2, t) -> Q.
  g_Y (a, u) slime; W (a+2, u) -X sticky fires 4, pulls g_Y + Y' at 6.
Injected (the forward machine's job): K fires at tau = 6, W fires at tau = 4; K, W and the solid T
are moved +1 by hand (K before tau = 4, W before 1, T before 6).
Checks every period that the state is the start shifted +1 (20 seeds x phases).

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rear7.py [PERIODS] [--trace]
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind  # noqa: E402
from fastflyer.research import simulate  # noqa: E402

PX, NX, PY, NY, PZ, NZ = range(6)
L = 7
R, C, S, T, U = (2, 1), (3, 1), (3, 2), (2, 2), (3, 3)
SEEDS = [0, 1, 2, 5, 42]
PHASES = [0, 7, 8, 15]


def at(x, row):
    return (x, row[0], row[1])


def start_blocks():
    """State at tau = -2 for the period whose rear is a = 4."""
    b = {}
    b[at(3, R)] = Block.piston(PX)                         # Z
    b[at(4, R)] = Block(Kind.PISTON_ARM)                   # Q's arm
    b[at(5, R)] = Block.piston(NX, sticky=True, state=2)   # Q (retracts now, pulls Z)
    b[at(6, R)] = Block.piston(PX)                         # P
    b[at(4, C)] = Block(Kind.REDSTONE_BLOCK)               # rho
    b[at(6, C)] = Block.piston(NX, sticky=True)            # K
    b[at(3, S)] = Block.piston(PX)                         # Y'
    b[at(5, S)] = Block.observer(NY)                       # O
    b[at(6, S)] = Block.piston(PX)                         # P_Y
    b[at(5, T)] = Block(Kind.SMOOTH_STONE)                 # T
    b[at(3, U)] = Block(Kind.SLIME)                        # g_Y
    b[at(4, U)] = Block(Kind.PISTON_ARM)                   # W's arm
    b[at(5, U)] = Block.piston(NX, sticky=True, state=1)   # W (retracts at tau = -1)
    return b


def build(seed, phase):
    f = Flyer(phase_x=phase, phase_z=phase, rng_state=seed, push_limit=2)
    f.set((0, 0, 0), Block(Kind.GLASS))  # anchor
    for p, blk in start_blocks().items():
        f.set(p, blk)
    return f


def find(f, row, kind):
    hits = [p for p, b in f.blocks() if (p[1], p[2]) == row and b.kind == kind]
    assert len(hits) == 1, (row, kind, hits)
    return hits[0]


def shift(f, row, kind):
    p = find(f, row, kind)
    blk = f.get(p) if hasattr(f, "get") else dict(f.blocks())[p]
    f.remove(p)
    f.set((p[0] + 1, p[1], p[2]), blk)


TMP = Path(tempfile.mkdtemp())


def tick(f, tau):
    m = tau % L
    if m == 4:
        shift(f, C, Kind.PISTON)   # K
    if m == 1 and tau > 0:
        shift(f, U, Kind.PISTON)   # W
    if m == 6:
        shift(f, T, Kind.SMOOTH_STONE)
    added = []
    if m == 6:
        x, y, z = find(f, C, Kind.PISTON)
        added.append(((x, y, z - 1), Block.observer(PZ, powered=True)))
    if m == 4:
        x, y, z = find(f, U, Kind.PISTON)
        added.append(((x, y, z + 1), Block.observer(NZ, powered=True)))
    for p, blk in added:
        f.set(p, blk)
    src, dst = TMP / "a.flyer", TMP / "b.flyer"
    f.save(src)
    simulate(src, dst, 1)
    g = Flyer.load(dst)
    for p, _ in added:
        g.remove(p)
    return g


def state(f):
    return {p: b for p, b in f.blocks() if b.kind != Kind.GLASS}


def show(f, tau):
    cells = sorted(state(f).items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0]))
    desc = " ".join(f"{p[0]},{p[1]}{p[2]}:{b.kind.name[:3]}{b.state if b.kind == Kind.PISTON else ''}"
                    f"{'m' if b.moving else ''}" for p, b in cells)
    print(f"tau {tau:3d}: {desc}")


def run(seed, phase, periods, trace=False):
    f = build(seed, phase)
    start = start_blocks()
    for n in range(periods * L):
        tau = n - 2
        f = tick(f, tau)
        if trace:
            show(f, tau + 1)
        if (n + 1) % L == 0:
            k = (n + 1) // L
            want = {(x + k, y, z): blk for (x, y, z), blk in start.items()}
            got = state(f)
            if got != want:
                return k - 1, got
    return periods, None


def main():
    periods = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 4
    if "--trace" in sys.argv:
        run(0, 0, periods, trace=True)
        return
    ok = 0
    for s in SEEDS:
        for ph in PHASES:
            done, bad = run(s, ph, periods)
            if bad is None:
                ok += 1
            else:
                print(f"seed {s} phase {ph}: {done} good periods, then mismatch")
    print(f"{ok}/{len(SEEDS) * len(PHASES)} runs reproduced the start shifted +1 per period "
          f"for {periods} periods")


if __name__ == "__main__":
    main()
