"""Variant of rear_visitor.py WITHOUT the teleport: A's free slot carries a pusher Y
(A pushes [Q, Y]); Y pushes {g_P, P_W} (slime g_P glued to P_W) +1 at tau 4, so every move is
physical. Injected pulses per period: W (10), P_W (0), W (4), Y (4). A and Q are fired from
inside as before.

Original docstring:
Rear option 1 in the real simulator: the slime-free core [A, Q] with its rear pusher A fired
by a -X visitor (HANDOFF 22:51-23:04).

Rows (z = 0): r = y 1 (core), t = y 2 (shuttle). L = 12. Start = tau 8 of the period in which
A (at column c) fired at tau 0:
  r: A (c, +X plain)   .   Q (c+2, -X sticky)
  t:                   .   X (c+2, observer facing -Y, pulse pending)  W (c+3, -X sticky)  .  P_W (c+5, -X sticky)
Per period (tau):
  8  X's pulse fires Q (internal)          10 Q pulls A; W fires (INJECTED): X back to column c+1
  0  X's back pulse fires A (internal): A pushes Q; W pulls X home; P_W fires (INJECTED)
  2  P_W pulls W +1 (done 3)               4  W fires (INJECTED): no push, pulls X +1 at 6
  5  P_W hops +1 (TELEPORT, still owed)    8  X's transport pulse fires Q again
(First try with L = 11 failed: W pulsed at 3, the tick P_W finishes moving it, so W was still
moving at the power snapshot and ignored the pulse.)
So both core pistons are fired from inside; the shuttle machinery (W twice, P_W, P_W's hop) is
still injected.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rear_visitor_y.py [PERIODS]
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind  # noqa: E402
from fastflyer.research import simulate  # noqa: E402

PX, NX, PY, NY, PZ, NZ = range(6)
X0, R, T = 4, 1, 2
L = 12
SEEDS = [0, 1, 2, 5, 42]
PHASES = [0, 7, 8, 15]


def start_blocks():
    return {
        (X0 + 0, R, 0): Block.piston(PX),                     # A
        (X0 + 2, R, 0): Block.piston(NX, sticky=True),        # Q
        (X0 + 2, T, 0): Block.observer(NY, powered=True),     # X
        (X0 + 3, T, 0): Block.piston(NX, sticky=True),        # W
        (X0 + 5, T, 0): Block.piston(NX, sticky=True),        # P_W
        (X0 + 3, R, 0): Block.piston(PX),                     # Y (in A's slot)
        (X0 + 5, R, 0): Block(Kind.SLIME),                    # g_P (glued to P_W)
    }


def build(seed, phase):
    f = Flyer(phase_x=phase, phase_z=phase, rng_state=seed, push_limit=2)
    f.set((0, 0, 0), Block(Kind.GLASS))  # anchor: keeps coordinates fixed when saved
    for p, blk in start_blocks().items():
        f.set(p, blk)
    return f


def t_pistons(f):
    return sorted(p for p, b in f.blocks() if b.kind == Kind.PISTON and p[1] == T and p[2] == 0)


# tick index i = tau - 8 (mod L)
INJECT = {2: ["W"], 4: ["P_W"], 8: ["W", "Y"]}
HOP = None  # no teleport: Y pushes {g_P, P_W}
TMP = Path(tempfile.mkdtemp())


def target(f, name):
    if name == "Y":
        return max(p for p, b in f.blocks() if b.kind == Kind.PISTON and p[1] == R and p[2] == 0
                   and b.direction == PX)
    w, pw = t_pistons(f)
    return w if name == "W" else pw


def tick(f, fire):
    added = []
    for name in fire:
        x, y, z = target(f, name)
        f.set((x, y, 1), Block.observer(NZ, powered=True))
        added.append((x, y, 1))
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
            pw = target(f, "P_W")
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
