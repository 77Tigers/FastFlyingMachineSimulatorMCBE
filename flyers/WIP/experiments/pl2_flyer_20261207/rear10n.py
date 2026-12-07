"""Rod-square rear, m = 4 (L = 10), eye link; one O_P pulse fires K and N (W's hop puller).

Rows r = (2,1), c = (3,1), u = (3,2), s = (2,2) as in rear7rod.py, but the link is [Q, O_P]: Z
pushes Q and an observer O_P (facing +Y) at 0; O_P pulses at 2 into slime G glued to K's back
(body {K, G}); K fires at 2 and pulls the rod at 4 = m. Y' fires at 4 (rod snapshot), O pulses
Q at 6, Q pulls Z at 8, Z fires at 10.
N (-X sticky) at (a+3,u) touches G too: it fires at 2 and pulls W (a+1,u) -> (a+2,u) at 4.
Still injected: W's pulse at tau = 0; hops: {K, G} and N +1 before tau = 7.
Ledger: eye link 0, rod -1 (one link short).

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rear10n.py [PERIODS] [--trace]
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind  # noqa: E402
from fastflyer.research import simulate  # noqa: E402

PX, NX, PY, NY, PZ, NZ = range(6)
L = 10
R, C, U, S = (2, 1), (3, 1), (3, 2), (2, 2)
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
    b[at(6, R)] = Block.observer(PY)                       # O_P (eye link front)
    b[at(4, C)] = Block.rod(PZ)                        # rho: rod facing g_Y
    b[at(6, C)] = Block.piston(NX, sticky=True)            # K
    b[at(7, C)] = Block(Kind.SLIME)                        # G glued to K's back
    b[at(3, S)] = Block.piston(PX)                         # Y'
    b[at(5, S)] = Block.observer(NZ)                       # O faces Q
    b[at(6, S)] = Block.piston(PX)                         # P_Y
    b[at(3, U)] = Block(Kind.SLIME)                        # g_Y
    b[at(5, U)] = Block.piston(NX, sticky=True)            # W (fires at tau = 0)
    b[at(7, U)] = Block.piston(NX, sticky=True)            # N (fires at 2 via G, pulls W at 4)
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


def find_x(f, row, kind, pick):
    hits = [p for p, b in f.blocks() if (p[1], p[2]) == row and b.kind == kind]
    return pick(hits)


def shift(f, row, kind, pick=None):
    p = find(f, row, kind) if pick is None else find_x(f, row, kind, pick)
    blk = f.get(p) if hasattr(f, "get") else dict(f.blocks())[p]
    f.remove(p)
    f.set((p[0] + 1, p[1], p[2]), blk)


TMP = Path(tempfile.mkdtemp())


def tick(f, tau):
    m = tau % L
    if m == 7:
        shift(f, C, Kind.SLIME)    # G first (K's +1 cell must be free), then K
        shift(f, C, Kind.PISTON)
        shift(f, U, Kind.PISTON, max)   # N
    added = []
    if m == 0:
        x, y, z = find_x(f, U, Kind.PISTON, min)   # W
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
