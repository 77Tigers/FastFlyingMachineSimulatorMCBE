"""Four slime-free cores sharing ONE rod rear (HANDOFF 23:2x; 3D version of rod_rear.py).

Row t = (y 5, z 5) holds the rod, W and P_W. Cores i = 1..4 sit in the four rows around t:
r1 = (4,5), r2 = (6,5), r3 = (5,4), r4 = (5,6); each is [A_i, Q_i] (A_i +X plain, Q_i -X sticky);
core 1's free slot carries Y, which pushes {g_P, P_W} as in rod_rear.py. The rod, pulled +1 by W
once per period, sits next to all four A_i arrival cells: four A fires per period from one rod
(fan-out 4, cf. rod_fan4.py). Timing as rod_rear.py (L = 9). Injected per period: Q_1..Q_4 (5),
Y (5), W (8), P_W (1): 7 pulses for 4 cores, versus 4 per core in rod_rear.py.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rod_rear4.py [PERIODS]
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind  # noqa: E402
from fastflyer.research import simulate  # noqa: E402

PX, NX, PY, NY, PZ, NZ = range(6)
X0 = 4
T = (5, 5)
ROWS = [(4, 5), (6, 5), (5, 4), (5, 6)]
OUT = {(4, 5): (-1, 0, PY), (6, 5): (1, 0, NY), (5, 4): (0, -1, PZ), (5, 6): (0, 1, NZ)}
L = 9
SEEDS = [0, 1, 2, 5, 42]
PHASES = [0, 7, 8, 15]


def start_blocks():
    b = {}
    for (y, z) in ROWS:
        b[(X0 + 0, y, z)] = Block.piston(PX)                   # A_i
        b[(X0 + 2, y, z)] = Block.piston(NX, sticky=True)      # Q_i
    y1, z1 = ROWS[0]
    b[(X0 + 3, y1, z1)] = Block.piston(PX)                     # Y (core 1's slot)
    b[(X0 + 4, y1, z1)] = Block(Kind.SLIME)                    # g_P (glued to P_W)
    b[(X0 + 1, T[0], T[1])] = Block.rod(PX)                    # rod (faces +X: row t holds no solid)
    b[(X0 + 3, T[0], T[1])] = Block.piston(NX, sticky=True)    # W
    b[(X0 + 4, T[0], T[1])] = Block.piston(NX, sticky=True)    # P_W
    return b


def build(seed, phase):
    f = Flyer(phase_x=phase, phase_z=phase, rng_state=seed, push_limit=2)
    f.set((0, 0, 0), Block(Kind.GLASS))  # anchor: keeps coordinates fixed when saved
    for p, blk in start_blocks().items():
        f.set(p, blk)
    return f


def t_pistons(f):
    return sorted(p for p, b in f.blocks() if b.kind == Kind.PISTON and (p[1], p[2]) == T)


# tick index i = tau - 5 (mod L)
INJECT = {0: ["Y", "Q1", "Q2", "Q3", "Q4"], 3: ["W"], 5: ["P_W"]}
HOP = None
TMP = Path(tempfile.mkdtemp())


def target(f, name):
    """Return (piston position, injector position, injector facing)."""
    if name.startswith("Q"):
        row = ROWS[int(name[1]) - 1]
        p = next(p for p, b in f.blocks() if b.kind == Kind.PISTON and (p[1], p[2]) == row
                 and b.direction == NX)
        dy, dz, d = OUT[row]
        return p, (p[0], p[1] + dy, p[2] + dz), d
    if name == "Y":
        row = ROWS[0]
        p = max(p for p, b in f.blocks() if b.kind == Kind.PISTON and (p[1], p[2]) == row
                and b.direction == PX)
        dy, dz, d = OUT[row]
        return p, (p[0], p[1] + dy, p[2] + dz), d
    w, pw = t_pistons(f)
    p = w if name == "W" else pw
    return p, (p[0], p[1] + 1, p[2]), NY   # from core 2's row side (empty at col 3/4)


def tick(f, fire):
    added = []
    for name in fire:
        _, q, d = target(f, name)
        assert f.get(q) is None, (name, q)
        f.set(q, Block.observer(d, powered=True))
        added.append(q)
    src, dst = TMP / "a.flyer", TMP / "b.flyer"
    f.save(src)
    simulate(src, dst, 1)
    g = Flyer.load(dst)
    for p in added:
        g.remove(p)
    return g


def state(f):
    return {p: (b.kind, b.direction, b.state, b.moving, getattr(b, "powered", None))
            for p, b in f.blocks() if b.kind != Kind.GLASS}


def run(seed, phase, periods):
    f = build(seed, phase)
    start = {p: (b.kind, b.direction, b.state, b.moving, getattr(b, "powered", None))
             for p, b in start_blocks().items()}
    for t in range(periods * L):
        i = t % L
        if i == HOP:
            pw = target(f, "P_W")[0]
            blk = f.get(pw)
            f.remove(pw)
            f.set((pw[0] + 1, pw[1], pw[2]), blk)
        f = tick(f, INJECT.get(i, []))
        if (t + 1) % L == 0:
            k = (t + 1) // L
            want = {(x + k, y, z): v for (x, y, z), v in start.items()}
            got = state(f)
            if got != want:
                return k - 1, got, want
    return periods, None, None


def main():
    periods = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 4
    ok = 0
    for s in SEEDS:
        for ph in PHASES:
            done, bad, want = run(s, ph, periods)
            if bad is None:
                ok += 1
            else:
                print(f"seed {s} phase {ph}: {done} good periods, then mismatch")
                for p in sorted(set(bad) | set(want)):
                    if bad.get(p) != want.get(p):
                        print("   ", p, "got", bad.get(p), "want", want.get(p))
    print(f"{ok}/{len(SEEDS) * len(PHASES)} runs reproduced the start shifted by +1 per period "
          f"for {periods} periods")


if __name__ == "__main__":
    main()
