"""Conflict count (non-power checker errors) of the n4_27 ring behind mixed_screw_pl15, per (phi, dx).  usage: python scanpd.py PHI"""
import sys, fit, collections, time
t0 = time.time(); phi = int(sys.argv[1])
bl, comps, extra, snap, disp = fit.engine_data()
for dx in range(10, 18):
    d = fit.build(phi, (dx, 3, 13), bl, comps, extra, disp)
    e = [x for x in d.check() if x[0] != 'power']
    bodies = collections.Counter(b for x in e for b in x[2:] if isinstance(b, str) and b[0] in 'XE' and len(b) <= 4)
    print('phi', phi, 'dx', dx, 'conflicts', len(e), dict(bodies) if len(e) < 30 else '')
print('%.1fs' % (time.time() - t0))
