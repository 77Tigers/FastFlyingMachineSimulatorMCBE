"""Gadget: a piston powered for ONE snapshot still stays extended 2 ticks (no early retraction).

A pushes a rod beside the probe at 0 (rod stationary at snapshot 2 only); B pushes the rod away
at 2. The probe extends at 2 and retracts at 4, not 3. So r >= e + 2 always (as tools/pl2_ugame.py
assumes), and the tau-2 race of the inchworm [P, Q, O] (HANDOFF 05:07) cannot be dodged by a
shorter hold on P. Result: 20/20 identical.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/min_extension.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rod_fan4 as m  # noqa: E402
from fastflyer import Flyer, Block, Kind  # noqa: E402


def build(seed, ph):
    f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=2)
    f.set((-5, 0, 0), Block(Kind.GLASS))
    f.set((5, 5, 5), Block.piston(m.PX))     # probe
    f.set((5, 7, 5), Block.rod(m.PX))        # rod
    f.set((5, 8, 5), Block.piston(m.NY))     # A pushes rod to (5,6,5) at 0
    f.set((4, 6, 5), Block.piston(m.PX))     # B pushes rod on at 2 (injected)
    return f


if __name__ == "__main__":
    m.build = build
    m.INJECT = {0: [((5, 9, 5), m.NY)], 2: [((3, 6, 5), m.PX)]}
    m.TICKS = 8
    m.main()
