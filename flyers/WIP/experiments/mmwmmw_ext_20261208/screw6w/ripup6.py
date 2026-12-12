"""Rip up one body's join cells (and its sigma image's): keep only the skeleton cells.  usage: python ripup6.py SRC.pkl BODY --keep SKEL.pkl OUT.pkl"""
import sys, pickle
sys.path.insert(0, '../ptp'); sys.path.insert(0, '../hring')
import gen6w
a = sys.argv; d = pickle.load(open(a[1], 'rb')); skel = pickle.load(open(a[a.index('--keep') + 1], 'rb')); n = a[2]
for m in (n, 'B' + n[1:]):
    B = d.bodies[m]
    for c in [c for c in B.cells if c not in skel.bodies[m].cells]: del B.cells[c]
pickle.dump(d, open(a[-1], 'wb')); print({k: len(B.cells) for k, B in d.bodies.items()})
