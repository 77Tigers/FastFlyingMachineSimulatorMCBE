"""Turns a flyer so that it flies up: upwards.py FLYER OUT.flyer. Chunks are columns of blocks, so it never crosses a border and every piston stays in its chunk for ever.
The border along z stays where it was in the flyer, and there is none the other way if it is not wider than 16."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from fastflyer import Flyer
DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
turn = lambda p: (-p[1], p[0], p[2])
if __name__ == '__main__':
    f = Flyer.load(sys.argv[1]); f._transform(turn, lambda d: DIRS.index(turn(DIRS[d]))); low, _ = f.bounds(); f.translate(*(-v for v in low)); f.phase_x, f.phase_z = 0, (f.phase_z + low[2]) % 16; f.save(sys.argv[2])
