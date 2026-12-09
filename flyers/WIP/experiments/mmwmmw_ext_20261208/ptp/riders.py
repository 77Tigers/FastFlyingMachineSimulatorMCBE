"""Per-slot cells + riders of the first bodies of a chain12 pickle.  python riders.py PKL [BODIES]"""
import pickle, sys
sys.path.insert(0, '.'); import gen2
d = pickle.load(open(sys.argv[1], 'rb')); L = d.loads()
for b in (sys.argv[2].split(',') if len(sys.argv) > 2 else ['X0', 'X1', 'X2']):
    print(b, len(d.bodies[b].cells), [(t, L[(b, t)][0] + L[(b, t)][1], L[(b, t)][3]) for t in range(6) if (b, t) in L])
