"""which carrier needs of one half have no candidate (after the rot180 name map): python cover13.py NA PAT"""
import sys, os, pickle, route13
NA, pat = int(sys.argv[1]), sys.argv[2]
d, g, cen = route13.full(NA, pat)
need = {(e[2], e[1]) for e in d.check() if e[0] == 'no_carrier'}
cov = set()
def pm(n):
    k = n[1:].rstrip('abps'); return route13.nm(int(k) + 13) + n[1 + len(k):]
for i in range(13):
    for v in pickle.load(open(f'work/c_{NA}_{pat}_{os.environ.get("CORNERS", "")}_{i}.pkl', 'rb')).values():
        cov |= v; cov |= {(pm(n), t) for n, t in v}
miss = sorted(need - cov); print(len(need), 'missing', len(miss), miss[:20])
