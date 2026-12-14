"""Gadget check: a piston pulled next to a stationary redstone block fires; when does it fire?

A (+X plain) at (4,4,4); sticky -X puller K at (6,4,4) with a pending observer at (6,4,5) facing -Z.
K extends at 0 into (5,4,4), retracts at 2 pulling A to (5,4,4), next to redstone at (5,5,4).
Prints the distinct action traces over 20 seeds x phases.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rs_arrive.py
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


def main():
    tmp = Path(tempfile.mkdtemp())
    sigs = {}
    for seed in [0, 1, 2, 5, 42]:
        for ph in [0, 7, 8, 15]:
            f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=2)
            f.set((4, 4, 4), Block.piston(PX))
            f.set((6, 4, 4), Block.piston(NX, sticky=True))
            f.set((6, 4, 5), Block.observer(NZ, powered=True))
            f.set((5, 5, 4), Block(Kind.REDSTONE_BLOCK))
            p = tmp / f"a{seed}_{ph}.flyer"
            f.save(p)
            out = subprocess.run([str(EXE), "trace", str(p), "0", "12"], capture_output=True,
                                 text=True, encoding="utf-8", timeout=60).stdout
            acts = tuple((int(m.group(1)), m.group(2), int(m.group(3))) for m in ACT.finditer(out))
            sigs.setdefault(acts, []).append((seed, ph))
    for acts, runs in sigs.items():
        print(len(runs), acts)


if __name__ == "__main__":
    main()
