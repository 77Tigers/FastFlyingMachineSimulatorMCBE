"""Rod rear (HANDOFF 23:2x): a rod is a PASSIVE rear block, pulled +1 once per period by W, and it
fires A by adjacency when A arrives next to it (Q's pull), then releases A when it is pulled on.
No shuttle: W fires once per period. Slime-free core [A, Q] with Y in A's slot pushing
{g_P, P_W} as in rear_visitor_y.py. L = 9. Frame: A at column c fires at tau 0.
  tau 0  A fires (it arrived next to the rod at -2), pushes [Q, Y]
  tau 1  W pulls the rod +1 (W fired at -1, INJECTED); A released, retracts at 2
  tau 1  P_W fires (INJECTED), pulls W +1 at 3
  tau 5  Y fires (INJECTED), pushes {g_P, P_W}; Q fires (INJECTED), pulls A at 7
  tau 7  A arrives next to the rod -> fires at 9 = L
Start = tau 5 (before the injections). A is fired from inside; W, P_W, Y, Q are injected.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rod_rear.py [PERIODS]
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
L = 9
SEEDS = [0, 1, 2, 5, 42]
PHASES = [0, 7, 8, 15]


def start_blocks():
    return {
        (X0 + 0, R, 0): Block.piston(PX),                     # A
        (X0 + 2, R, 0): Block.piston(NX, sticky=True),        # Q
        (X0 + 3, R, 0): Block.piston(PX),                     # Y (in A's slot)
        (X0 + 4, R, 0): Block(Kind.SLIME),                    # g_P (glued to P_W)
        (X0 + 1, T, 0): Block.rod(PY),                        # rod (faces +Y, nothing there)
        (X0 + 3, T, 0): Block.piston(NX, sticky=True),        # W
        (X0 + 4, T, 0): Block.piston(NX, sticky=True),        # P_W
    }


def build(seed, phase):
    f = Flyer(phase_x=phase, phase_z=phase, rng_state=seed, push_limit=2)
    f.set((0, 0, 0), Block(Kind.GLASS))  # anchor: keeps coordinates fixed when saved
    for p, blk in start_blocks().items():
        f.set(p, blk)
    return f


def t_pistons(f):
    return sorted(p for p, b in f.blocks() if b.kind == Kind.PISTON and p[1] == T and p[2] == 0)


# tick index i = tau - 5 (mod L)
INJECT = {0: ["Y", "Q"], 3: ["W"], 5: ["P_W"]}
HOP = None  # no teleport: Y pushes {g_P, P_W}
TMP = Path(tempfile.mkdtemp())


def target(f, name):
    if name == "Q":
        return next(p for p, b in f.blocks() if b.kind == Kind.PISTON and p[1] == R and p[2] == 0
                    and b.direction == NX)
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
