"""A flyer as text (see mini.rs) to a .flyer: save.py PL OUT "x,y,z,KIND .."."""
import os, sys; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4)))
from fastflyer import Flyer, Block, Kind
PLAIN = dict(s='SLIME', h='HONEY', r='REDSTONE', t='STONE', g='TERRACOTTA'); f = Flyer(push_limit=int(sys.argv[1]))
for w in sys.argv[3].split():
    x, y, z, c = w.split(','); p = (int(x) + 4, int(y) + 4, int(z) + 4)
    f.set(p, Block(next(k for k in Kind if PLAIN[c] in k.name)) if c in PLAIN else Block.piston(int(c), False) if c.isdigit() else Block.piston(ord(c) - 65, True))
f.save(sys.argv[2])
