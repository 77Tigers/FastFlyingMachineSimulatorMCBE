"""Gadget check: a rod moved out and back by a sticky shuttle piston (HANDOFF "toolbox").

S (sticky, +Y) at (5,3,4) with rod R (facing +X) at (5,4,4) in front of it. S is pulsed at tick 0
(injected) and at tick 10: it pushes R to (5,5,4) and pulls it back at 2.
Probe pistons:
  A (-Z plain) at (5,5,3): touches R's out cell (5,5,4) only  -> one extension at s+2, back at s+4.
  B (+Z plain) at (5,4,5): touches R's home cell (5,4,4) only -> held while R is home, released at
     s+1, re-armed at s+4.
Prints the distinct action traces over 20 seeds x phases.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rod_shuttle.py
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind  # noqa: E402
from fastflyer.research import simulate  # noqa: E402

PX, NX, PY, NY, PZ, NZ = range(6)
EXE = ROOT / "target/release/fastflyer-research"
ACT = re.compile(r"ACTION Tick (\d+) · (\w+(?: failed)?) @ \((-?\d+), (-?\d+), (-?\d+)\)")
INJECT = {0: [((4, 3, 4), PX)], 10: [((4, 3, 4), PX)]}
TICKS = 16


def build(seed, ph):
    f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=2)
    f.set((0, 0, 0), Block(Kind.GLASS))
    f.set((5, 3, 4), Block.piston(PY, sticky=True))  # S
    f.set((5, 4, 4), Block.rod(PX))                   # R (faces +X: nothing there)
    f.set((5, 5, 3), Block.piston(NZ))                # A: touches out cell (5,5,4) only
    f.set((5, 4, 5), Block.piston(PZ))                # B: touches home cell (5,4,4) only
    return f


def run(seed, ph, tmp):
    f = build(seed, ph)
    acts = []
    for t in range(TICKS):
        added = [p for p, _ in INJECT.get(t, [])]
        for p, d in INJECT.get(t, []):
            f.set(p, Block.observer(d, powered=True))
        src, dst = tmp / "a.flyer", tmp / "b.flyer"
        f.save(src)
        out = subprocess.run([str(EXE), "trace", str(src), "0", "1"], capture_output=True,
                             text=True, encoding="utf-8", timeout=60).stdout
        acts += [(t, m.group(2), (int(m.group(3)), int(m.group(4)), int(m.group(5))))
                 for m in ACT.finditer(out) if "finish" not in m.group(2)]
        simulate(src, dst, 1)
        f = Flyer.load(dst)
        for p in added:
            f.remove(p)
    return tuple(sorted(acts))  # order inside a tick is the RNG's, compare as sets


def main():
    tmp = Path(tempfile.mkdtemp())
    sigs = {}
    for seed in [0, 1, 2, 5, 42]:
        for ph in [0, 7, 8, 15]:
            sigs.setdefault(run(seed, ph, tmp), []).append((seed, ph))
    for acts, runs in sigs.items():
        print(len(runs), "runs")
        for a in acts:
            print("   ", a)


if __name__ == "__main__":
    main()
