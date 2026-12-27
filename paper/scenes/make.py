"""Makes the small scenes that the figures of the paper step through: python paper/scenes/make.py"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from fastflyer import Block, Flyer, Kind

piston = Flyer(push_limit=12)
piston.set((0, 0, 0), Block.observer(0, powered=True))
piston.set((1, 0, 0), Block.piston(0, sticky=True))
piston.set((2, 0, 0), Block(Kind.SLIME))
piston.save(HERE / "piston.flyer")
