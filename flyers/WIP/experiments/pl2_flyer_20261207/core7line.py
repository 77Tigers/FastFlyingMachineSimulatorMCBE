"""Variant of core7.py: the two sources form ONE pushed line [R1, O] in row s'' (L = 7).

compact_slime (PL3) = {A, g2, O2} + {g, Q, O1}: each body carries the observer that fires the
other body's... (its own) piston. At PL2 the bodies are only {A, g2} and {g, Q}; the sources live
outside, in rows that touch the pistons but no slime:
  rows r = (2,1): A (+X plain), g (slime)      s  = (2,2): g2 (slime), Q (-X sticky)
       r'= (3,1): R1 (rod) touches A           s''= (3,2): O (observer facing -Y) faces Q
Frame: A at (a, r) fires at 0 (held by R1 at (a, r')), pushes {g, Q}; R1 and O move +1 at 1
(A retracts at 2); O pulses at 3, Q fires at 3 and pulls {g2, A} at 5; A fires at 7 = L.
Injected (the "conveyor" still owed): R1 and O teleported +1 at tau = 1 (mod 7), O's pulse at 3.
No piston pulse is injected.

Here R1 (rod, facing -Y) sits in row s'' = (3,2) and hard-powers g2 (which powers A); O sits
just ahead of R1 in the same row, so [R1, O] is a pushed line. Its pusher V (+X plain) sits
behind R1. V fires at tau = 1 (injected pulse) and hops +1 at tau = 6 (teleport); everything
else is real. V may only arrive next to g2's old cell after g2 has been pulled (tau 5).

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/core7line.py [PERIODS] [--trace]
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
R, S, SL = (2, 1), (2, 2), (3, 2)
SEEDS = [0, 1, 2, 5, 42]
PHASES = [0, 7, 8, 15]


def at(x, row):
    return (x, row[0], row[1])


def start_blocks():
    """State at tau = -2 for the period whose A fires at x = a = 4."""
    b = {}
    b[at(3, R)] = Block.piston(PX)                         # A (pulled to 4 now)
    b[at(5, R)] = Block(Kind.SLIME)                        # g
    b[at(3, S)] = Block(Kind.SLIME)                        # g2
    b[at(4, S)] = Block(Kind.PISTON_ARM)                   # Q's arm
    b[at(5, S)] = Block.piston(NX, sticky=True, state=2)   # Q (retracts now)
    b[at(2, SL)] = Block.piston(PX)                        # V (hops to 3 at tau = -1)
    b[at(4, SL)] = Block.rod(NY)                           # R1 faces g2's cell
    b[at(5, SL)] = Block.observer(NY)                      # O faces Q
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
    blk = dict(f.blocks())[p]
    f.remove(p)
    f.set((p[0] + 1, p[1], p[2]), blk)


TMP = Path(tempfile.mkdtemp())


def tick(f, tau):
    m = tau % L
    if m == 6:
        shift(f, SL, Kind.PISTON)  # V's hop
    added = []
    if m == 1:
        x, y, z = find(f, SL, Kind.PISTON)
        added.append(((x, y + 1, z), Block.observer(NY, powered=True)))  # V's pulse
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
