"""PL2 pack engine (5 pistons, 9 blocks) in the real simulator, with injected pulses.

Layout at stage 0 of a period (x = p + offset; rows R0 = y 1, R1 = y 2, z = 0):
  R0: P_r(0, +X plain)  Q_r(1, -X sticky)  P'(2, +X plain)  .  S''(4, slime)
  R1: O(-1, observer +X, pulse pending)  g_Pi(0, slime)  Q_Pi(1, -X sticky)  g'(2, slime)  .  Q'(4, -X sticky)
Bodies: {P_r} pulled by Q_r; [Q_r, P'] pushed by P_r; {S'', Q'} pushed by P';
{g', Q_Pi} pulled by Q'; pack {g_Pi, O} pulled by Q_Pi.
Schedule (L = 12): P_r 0 (fired by the pack: O -> g_Pi -> P_r), Q_r 4, Q' 4, P' 8, Q_Pi 8.
Injected here: Q_r, Q' at 4 and P', Q_Pi at 8 (from z = +1, facing -Z).

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/engine.py [PERIODS] [--no-inject]
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind  # noqa: E402
from fastflyer.research import simulate  # noqa: E402

PX, NX, PY, NY, PZ, NZ = range(6)
X0, Y0, Y1 = 4, 1, 2
L = 12
SEEDS = [0, 1, 2, 5, 42]
PHASES = [0, 7, 8, 15]


def start_blocks():
    b = {}
    b[(X0 + 0, Y0, 0)] = Block.piston(PX)
    b[(X0 + 1, Y0, 0)] = Block.piston(NX, sticky=True)
    b[(X0 + 2, Y0, 0)] = Block.piston(PX)
    b[(X0 + 4, Y0, 0)] = Block(Kind.SLIME)
    b[(X0 - 1, Y1, 0)] = Block.observer(PX, powered=True)
    b[(X0 + 0, Y1, 0)] = Block(Kind.SLIME)
    b[(X0 + 1, Y1, 0)] = Block.piston(NX, sticky=True)
    b[(X0 + 2, Y1, 0)] = Block(Kind.SLIME)
    b[(X0 + 4, Y1, 0)] = Block.piston(NX, sticky=True)
    return b


def build(seed, phase):
    f = Flyer(phase_x=phase, phase_z=phase, rng_state=seed, push_limit=2)
    f.set((0, 0, 0), Block(Kind.GLASS))  # anchor: keeps coordinates fixed when saved
    for p, blk in start_blocks().items():
        f.set(p, blk)
    return f


def pistons(f, y, direction):
    return sorted(p for p, b in f.blocks() if b.kind == Kind.PISTON and p[1] == y and p[2] == 0
                  and b.direction == direction)


def targets(f, name):
    if name == "Q_r":
        return pistons(f, Y0, NX)[0]
    if name == "P'":
        return pistons(f, Y0, PX)[-1]
    if name == "Q_Pi":
        return pistons(f, Y1, NX)[0]
    if name == "Q'":
        return pistons(f, Y1, NX)[-1]
    raise KeyError(name)


INJECT = {4: ["Q_r", "Q'"], 8: ["P'", "Q_Pi"]}
TMP = Path(tempfile.mkdtemp())


def tick(f, fire):
    added = []
    for name in fire:
        x, y, z = targets(f, name)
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
    return {p: b for p, b in f.blocks() if b.kind != Kind.GLASS}


def run(seed, phase, periods, inject=True):
    f = build(seed, phase)
    start = start_blocks()
    for t in range(periods * L):
        fire = INJECT.get(t % L, []) if inject else []
        f = tick(f, fire)
        if (t + 1) % L == 0:
            k = (t + 1) // L
            want = {(x + k, y, z): blk for (x, y, z), blk in start.items()}
            got = state(f)
            if got != want:
                return k - 1, got
    return periods, None


def main():
    periods = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 3
    inject = "--no-inject" not in sys.argv
    ok = 0
    for s in SEEDS:
        for ph in PHASES:
            done, bad = run(s, ph, periods, inject)
            if bad is None:
                ok += 1
            else:
                print(f"seed {s} phase {ph}: {done} good periods, then mismatch")
                for p, blk in sorted(bad.items()):
                    print("   ", p, blk.kind.name, blk.direction, "state", blk.state, "moving", blk.moving)
    print(f"{ok}/{len(SEEDS) * len(PHASES)} runs reproduced the start shifted by +1 per period "
          f"for {periods} periods (inject={inject})")


if __name__ == "__main__":
    main()
