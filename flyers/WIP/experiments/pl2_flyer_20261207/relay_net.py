"""Gadget check: slime-free inchworm network pieces (HANDOFF "22:08 slime-free inchworm networks").

Row C = (2,1), row N = (3,1) (side neighbours).
  S-machine (phase 0) in C: Z (+X) (0,C), Y (-X sticky) (1,C), relay stone (2,C).
  front machine (phase 4) in C: Z (4,C), Y (5,C), stone (6,C).
  O-machine (phase 2) in N: Z (0,N), Y (1,N), observer O (2,N) facing -Y (into row C).
Injected: pulses to S.Z at 0 and O-machine Z at 2.
Expected: O pushed at 2 pulses at 4 into the relay at (3,C): S.Y and the front Z fire at 4;
S.Y pulls S.Z at 6.  Prints the distinct action traces over 20 seeds x phases.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/relay_net.py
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
C, N = (2, 1), (3, 1)
# injected observers sit below the pistons (row (2,0) / (3,0)), facing +Z into them
INJECT = {0: [((0, 2, 0), PZ)], 2: [((0, 3, 0), PZ)]}
TICKS = 10


def at(x, row):
    return (x, row[0], row[1])


def build(seed, ph):
    f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=2)
    f.set((-5, 0, 0), Block(Kind.GLASS))
    f.set(at(0, C), Block.piston(PX))
    f.set(at(1, C), Block.piston(NX, sticky=True))
    f.set(at(2, C), Block(Kind.SMOOTH_STONE))
    f.set(at(4, C), Block.piston(PX))
    f.set(at(5, C), Block.piston(NX, sticky=True))
    f.set(at(6, C), Block(Kind.SMOOTH_STONE))
    f.set(at(0, N), Block.piston(PX))
    f.set(at(1, N), Block.piston(NX, sticky=True))
    f.set(at(2, N), Block.observer(NY))
    return f


def run(seed, ph, tmp):
    f = build(seed, ph)
    acts = []
    for t in range(TICKS):
        g = next(p for p, b in f.blocks() if b.kind == Kind.GLASS)
        dx, dy, dz = g[0] + 5, g[1], g[2]  # saving may translate coordinates
        added = [(p[0] + dx, p[1] + dy, p[2] + dz) for p, _ in INJECT.get(t, [])]
        for p, (_, d) in zip(added, INJECT.get(t, [])):
            f.set(p, Block.observer(d, powered=True))
        src, dst = tmp / "a.flyer", tmp / "b.flyer"
        f.save(src)
        gs = next(p for p, b in Flyer.load(src).blocks() if b.kind == Kind.GLASS)
        sx, sy, sz = gs[0] + 5, gs[1], gs[2]  # frame of the saved file (save may translate)
        out = subprocess.run([str(EXE), "trace", str(src), "0", "1"], capture_output=True,
                             text=True, encoding="utf-8", timeout=60).stdout
        acts += [(t, m.group(2), (int(m.group(3)) - sx, int(m.group(4)) - sy, int(m.group(5)) - sz))
                 for m in ACT.finditer(out) if "finish" not in m.group(2)]
        simulate(src, dst, 1)
        f = Flyer.load(dst)
        g1 = next(p for p, b in f.blocks() if b.kind == Kind.GLASS)
        ox, oy, oz = g1[0] - g[0], g1[1] - g[1], g1[2] - g[2]  # translation by save/load
        for p in added:
            f.remove((p[0] + ox, p[1] + oy, p[2] + oz))
    g = next(p for p, b in f.blocks() if b.kind == Kind.GLASS)
    final = sorted(((p[0] - g[0] - 5, p[1] - g[1], p[2] - g[2]), b.kind.name)
                   for p, b in f.blocks() if b.kind != Kind.GLASS)
    return tuple(sorted(acts)), tuple(final)


def main():
    tmp = Path(tempfile.mkdtemp())
    sigs = {}
    for seed in [0, 1, 2, 5, 42]:
        for ph in [0, 7, 8, 15]:
            sigs.setdefault(run(seed, ph, tmp), []).append((seed, ph))
    for (acts, final), runs in sigs.items():
        print(len(runs), "runs")
        for a in acts:
            print("   ", a)
        print("    final:", final)


if __name__ == "__main__":
    main()
