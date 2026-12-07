"""Gadget check: glued release block G (HANDOFF "glued release block").

K (-X sticky) at (6,3,1) with slime G at (6,4,1) glued to its side; rod R2 at (6,5,1) faces -Y
into G, so K is held (level power through G). Stone T at (4,3,1) is K's pull target.
V (+X) at (5,5,1) pushes R2 away at tick 5 (injected): K should retract at 6, pulling T.
M (-X sticky) at (8,4,1) pulls G at 10 (injected at 8), dragging K: {G, K} hops +1, G is faced by
R2 again, so K should re-fire at 12 with no pulse.
Prints the distinct action traces over 20 seeds x phases.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/g_release.py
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
INJECT = {5: [((5, 5, 0), PZ)], 8: [((8, 4, 0), PZ)]}
TICKS = 14


def build(seed, ph):
    f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=2)
    f.set((0, 0, 0), Block(Kind.GLASS))
    f.set((6, 3, 1), Block.piston(NX, sticky=True))  # K
    f.set((6, 4, 1), Block(Kind.SLIME))               # G
    f.set((6, 5, 1), Block.rod(NY))                   # R2
    f.set((4, 3, 1), Block(Kind.SMOOTH_STONE))        # T
    f.set((5, 5, 1), Block.piston(PX))                # V
    f.set((8, 4, 1), Block.piston(NX, sticky=True))   # M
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
    final = sorted((p, b.kind.name) for p, b in f.blocks() if b.kind != Kind.GLASS)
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
