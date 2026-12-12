import sys, pickle, pathlib, copy
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from v1add import errset
from fix1 import tries
def W(s): return tuple(1 if c == 'm' else 0 for c in s)
d = pickle.load(open('v1_sym.pkl', 'rb'))
for name, w, m, c in [('g_X2Qa', 'mmmwmw', 'H', (-3, 4, 3)), ('g_X5Qa', 'mmmwmw', 'S', (-3, 1, -1))]:
    d.body(name, W(w), m); d.glue(name, c)
from collections import Counter
errs = d.check(); print(Counter(e[0] for e in errs)); [print(e) for e in errs[:10]]
pickle.dump(d, open('v1_s2.pkl', 'wb'))
