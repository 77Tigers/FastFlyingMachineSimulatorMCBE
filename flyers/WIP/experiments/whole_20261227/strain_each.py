"""Does the strain on one segment tell that it will be heavy? strain_each.py MOVES/CYCLE FLYER..: over all segments of the flyers, how load goes with partners and with the strain on the segment's own links, and the strain of the whole graph per flyer."""
import collections, sys
import numpy as np
from thin import graphs, EXE, partners
from strain import strain
S = graphs.Space(EXE, *map(int, sys.argv[1].split('/'))); rows = []
for f in sys.argv[2:]:
    try: g, loads = graphs.look(EXE, f); i = S.inner(g)
    except Exception as e: print('left out', f, type(e).__name__); continue
    if not i: continue
    all_, per, x = strain(S, *i, each=True); p = partners(len(i[0]), i[1]); print(f'{all_:6.1f}', max(loads), loads.count(max(loads)), len(loads), f)
    rows += [(len(p[v]), per[v], loads[v]) for v in range(len(loads))]
R = np.array(rows); by = collections.defaultdict(list); [by[int(a)].append((b, c)) for a, b, c in rows]
print('load against partners', round(np.corrcoef(R[:, 0], R[:, 2])[0, 1], 2), 'against own strain', round(np.corrcoef(R[:, 1], R[:, 2])[0, 1], 2))
for k, v in sorted(by.items()):
    v = np.array(v); print(k, 'partners', len(v), 'segments, load against own strain', round(np.corrcoef(v.T)[0, 1], 2) if len(v) > 3 and v[:, 1].std() else '-', 'loads', dict(sorted(collections.Counter(v[:, 1].astype(int)).items())))
