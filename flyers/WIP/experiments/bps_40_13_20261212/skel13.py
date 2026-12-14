"""skeleton check of ring13 for link-offset patterns: python skel13.py NA PATTERN  (PATTERN = 13 digits for one half,
links i -> i+1, i = 0..12; the half repeats by symmetry)"""
import sys, time, collections
import ring13
NA = int(sys.argv[1]); pat = [int(c) for c in (sys.argv[2].split(',') if ',' in sys.argv[2] else sys.argv[2])]
t0 = time.time()
g, cen = ring13.geometry(NA)
d = ring13.build(g, pat + pat)
e = d.check()
c = collections.Counter(x[0] for x in e)
print(dict(c), f'{time.time() - t0:.1f}s')
for x in e:
    if x[0] != 'no_carrier': print(' ', x)
