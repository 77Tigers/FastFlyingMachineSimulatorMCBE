"""Gadget: a rod VISIT that hard-powers a glazed relay (checks the u-game v7 power options).

W (-X sticky) pushes rod R (facing -X) one cell back at 0, so R faces glazed G; the probe beside G
(not beside R) extends at 2 and retracts at 4, after W pulls R home at 2.
Result (5 seeds x 4 phases): 20/20 identical: extend W 0, extend probe 2, retract W 2,
retract probe 4. Matches tools/pl2_ugame.py: e = W ext + 2, r = W ret + 2.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/rod_relay_visit.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rod_fan4 as m  # noqa: E402
from fastflyer import Flyer, Block, Kind  # noqa: E402


def build(seed, ph):
    f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=2)
    f.set((-5, 0, 0), Block(Kind.GLASS))
    f.set((7, 5, 5), Block.piston(m.NX, sticky=True))  # W (pulsed at 0 by the injector)
    f.set((6, 5, 5), Block.rod(m.NX))                  # R, facing -X
    f.set((4, 5, 5), Block(Kind.GLAZED_TERRACOTTA))    # G
    f.set((4, 4, 5), Block.piston(m.PX))               # probe beside G only
    return f


if __name__ == "__main__":
    m.build = build
    m.TICKS = 8
    m.main()
