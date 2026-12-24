"""Counts the blocks of .flyer files per kind (see FORMAT.md): count.py FILE .."""
import sys, collections
KINDS = 'air slime honey stone glass terracotta redstone observer rod piston arm'.split()
def count(path):
    b = open(path, 'rb').read(); i = 16
    def num():
        nonlocal i; v = s = 0
        while True:
            c = b[i]; i += 1; v |= (c & 127) << s; s += 7
            if c < 128: return v
    pl = num(); out = collections.Counter()
    for _ in range(num()):
        num(); num(); num()
        for _ in range(num()):
            c = b[i + 2] | b[i + 3] << 8; i += 4; out[KINDS[c & 15] + (' sticky' if c & 15 == 9 and c >> 8 & 1 else '')] += 1
    return pl, dict(out)
if __name__ == '__main__':
    for p in sys.argv[1:]: print(p, *count(p))
