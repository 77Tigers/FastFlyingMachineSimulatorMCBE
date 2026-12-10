"""Export a ring with prescribed front helper bodies: front prescribed, ring natural.
usage: python run_fs1.py [LIMIT] [--pkl fs1.pkl] [--tag fs1] [--samples]   (default: the RB-less PL18 ring fs1.pkl)"""
import sys, pickle, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
import spacetime
from spacetime_contract import export
PKL = sys.argv[sys.argv.index('--pkl') + 1] if '--pkl' in sys.argv else 'fs1.pkl'
TAG = sys.argv[sys.argv.index('--tag') + 1] if '--tag' in sys.argv else 'fs1'
d = pickle.load(open(HERE / PKL, 'rb'))
lim = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 18
from spacetime import nb
def split(d, ring=False):
    """each helper body becomes one prescribed body per connected piece (glue joins its neighbours)."""
    for n in [n for n in d.bodies if n.startswith('X') == ring]:
        b = d.bodies[n]; cs = dict(b.cells); left = set(cs); comps = []
        while left:
            st = [left.pop()]; c = set(st)
            while st:
                x = st.pop()
                for y in nb(x):
                    if y in left and (cs[x][0] == 'G' or cs[y][0] == 'G'): left.remove(y); c.add(y); st.append(y)
            comps.append(sorted(c))
        if len(comps) == 1: continue
        del d.bodies[n]
        for i, c in enumerate(sorted(comps, key=lambda c: (cs[c[0]][0] != 'G', c))):
            m = f'{n}#{i}'; d.body(m, b.word, b.mat)
            for x in c: d.bodies[m].cells[x] = cs[x]
    return d
ringd = split(__import__('copy').deepcopy(d), ring=True)
bad = [n for n in ringd.bodies if '#' in n and n.startswith('X')]
if bad: print('WARNING: ring bodies not connected (the sim moves only the connected part):', bad)
d = split(d)
print('prescribed pieces', sum(1 for n in d.bodies if not n.startswith('X')),
      'cells', sum(len(b.cells) for n, b in d.bodies.items() if not n.startswith('X')))
ring = [n for n in d.bodies if n.startswith('X')]
CAPIN = int(sys.argv[sys.argv.index('--cap') + 1]) if '--cap' in sys.argv else 4
helpers = {n: CAPIN for n in d.bodies if not n.startswith('X')}
res = export(d, HERE / f'out_{TAG}_{lim}', inputs=helpers, outputs=ring, limit=lim,
             samples='--samples' in sys.argv, name=f'front_power_{TAG}')
for k, v in res.items(): print(k, v[0]); print(v[1])
