"""PL2 self-firing shuttle ("oscillator") check in the real simulator.

R (sticky, faces +Y) at (0,0,0); slime g at (0,1,0) in R's front; observer W at (1,1,0) glued to g,
facing -Y, pulse pending; smooth stone T at (1,0,0) beside R. W's home pulse hard-powers T, T powers
R, R pushes {g, W} (2 blocks, PL2) out and pulls them back, W's next home pulse fires R again.
At PL1 a shuttle cannot fire itself; at PL2 the glued pack puts W diagonal to R, facing T.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/osc.py [TICKS]
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind  # noqa: E402

PX, NX, PY, NY, PZ, NZ = range(6)
EXE = ROOT / "target/release/fastflyer-research"
ACT = re.compile(r"ACTION Tick (\d+) · (\w+(?: failed)?) @ \((-?\d+), (-?\d+), (-?\d+)\)")


def build(seed, phase):
    f = Flyer(phase_x=phase, phase_z=phase, rng_state=seed, push_limit=2)
    f.set((4, 4, 4), Block.piston(PY, sticky=True))   # R
    f.set((4, 5, 4), Block(Kind.SLIME))                # g
    f.set((5, 5, 4), Block.observer(NY, powered=True))  # W
    f.set((5, 4, 4), Block(Kind.SMOOTH_STONE))         # T
    return f


def main():
    ticks = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    tmp = Path(tempfile.mkdtemp())
    sigs = {}
    for seed in [0, 1, 2, 5, 42]:
        for ph in [0, 7, 8, 15]:
            p = tmp / f"osc_{seed}_{ph}.flyer"
            build(seed, ph).save(p)
            out = subprocess.run([str(EXE), "trace", str(p), "0", str(ticks)], capture_output=True,
                                 text=True, encoding="utf-8").stdout
            acts = tuple((int(m.group(1)), m.group(2)) for m in ACT.finditer(out))
            sigs.setdefault(acts, []).append((seed, ph))
    for acts, runs in sigs.items():
        print(f"{len(runs)} runs: {acts[:12]} ... ({len(acts)} actions)")


if __name__ == "__main__":
    main()
