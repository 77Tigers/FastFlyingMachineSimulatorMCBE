"""Copy the additions NEW made over BASE to their 2-fold images (X_i <-> X_i+3, (x,y,z) -> (x,5-y,2-z)).
usage: python sym.py BASE.pkl NEW.pkl OUT.pkl"""
import sys, pickle, re, copy
import v1add  # sets sys.path
def img(c): return (c[0], 5 - c[1], 2 - c[2])
def imgd(k): return {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}[k]
def iname(n, d):
    m = re.sub(r'X(\d)', lambda g: 'X%d' % ((int(g.group(1)) + 3) % 6), n)
    return m if m in d.bodies or not any(m.startswith(k) for k in d.bodies) else m
def symmetrize(base, new):
    d = copy.deepcopy(new)
    def bn(n):
        m = re.sub(r'X(\d)', lambda g: 'X%d' % ((int(g.group(1)) + 3) % 6), n)
        return m if m in d.bodies else n
    for n, b in new.bodies.items():
        old = base.bodies[n].cells if n in base.bodies else {}
        for c, v in b.cells.items():
            if old.get(c) == v: continue
            v2 = ('O', imgd(v[1])) if v[0] == 'O' else v
            d.bodies[bn(n)].cells[img(c)] = v2
    names = {p.name for p in base.pistons}
    have = {p.name for p in d.pistons}
    for p in new.pistons:
        if p.name in names: continue
        m = re.sub(r'X(\d)', lambda g: 'X%d' % ((int(g.group(1)) + 3) % 6), p.name)
        if m in have: continue
        d.piston(m, p.sticky, p.f, img(p.pf), bn(p.victim))
    return d
if __name__ == '__main__':
    base = pickle.load(open(sys.argv[1], 'rb')); new = pickle.load(open(sys.argv[2], 'rb'))
    d = symmetrize(base, new)
    from collections import Counter
    e = d.check(); print('errors', len(e), Counter(x[0] for x in e))
    for x in e[:10]: print(x)
    d.report()
    pickle.dump(d, open(sys.argv[3], 'wb'))
