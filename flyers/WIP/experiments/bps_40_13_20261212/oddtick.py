"""Odd-tick release test: a sticky held extended by a redstone block retracts ONE tick after the block starts moving.
P (sticky, +X) starts extended (state 2) and is powered by R beside it.  Q, powered by R2 at tick 0, pushes R away.
At tick 1 R is still moving, so it powers nothing, and P (state 2, unpowered) retracts at tick 1: an odd tick.
usage: python oddtick.py OUT.flyer   then   target/release/fastflyer-research trace OUT.flyer 0 4"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from fastflyer import Flyer, Block, Kind
f = Flyer()
f.set((0, 0, 0), Block.piston(0, sticky=True, state=2))   # P: held extended
f.set((1, 0, 0), Block(Kind.PISTON_ARM, direction=0))
f.set((0, 0, 1), Block(Kind.REDSTONE_BLOCK))               # R: holds P
f.set((0, 1, 1), Block.piston(3))                          # Q: faces -Y, pushes R off P (R is in front: Q ignores it)
f.set((0, 2, 1), Block(Kind.REDSTONE_BLOCK))               # R2: powers Q at tick 0
f.save(sys.argv[1])
