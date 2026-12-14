"""Gadget: the inchworm [P, Q] with Q held by a ROD one cell ahead in the same row (not carried).

P (+X) is pulsed at 0 and pushes Q onto the rod R's back; Q (-X sticky) is then held by R. P's arm
is retracting at tau 2, when Q is first powered: an observer-fired Q would race (race_q2.py), but a
rod-held Q stays angry and retries. Pusher B is pulsed at 6 and moves slime S, with R glued to it,
+1; R leaves Q, so Q retracts and pulls P +1. Every block moves +X exactly once: this fits the
u-model (a same-row rod at Q's back that moves independently). It is a candidate source type the
search did not have (it only had side-row rods).

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rodq_inchworm.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rod_fan4 as m  # noqa: E402
from fastflyer import Flyer, Block, Kind  # noqa: E402


def build(seed, ph):
    f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=2)
    f.set((-5, 0, 0), Block(Kind.GLASS))
    f.set((4, 5, 5), Block.piston(m.PX))               # P
    f.set((5, 5, 5), Block.piston(m.NX, sticky=True))  # Q
    f.set((7, 5, 5), Block.rod(m.PZ))                  # R (faces +Z, empty)
    f.set((7, 6, 5), Block(Kind.SLIME))                # S, glued to R
    f.set((6, 6, 5), Block.piston(m.PX))               # B pushes {S, R}
    return f


if __name__ == "__main__":
    m.build = build
    m.INJECT = {0: [((3, 5, 5), m.PX)], 6: [((5, 6, 5), m.PX)]}
    m.TICKS = 14
    m.main()
