"""Which tight 6-ring layouts (../ptp/tightR_6.json) give a clean gen6w skeleton (only no_carrier errors)?
Layouts are deduplicated on what tight6 uses (P, Q, K of bodies 0..2 and K3).  Stops after 4.5 s; resume with START.
usage: python scan6.py [START]   -> prints the clean (idx, rev) and the index to resume from"""
import sys, time, json
import gen6w
t0 = time.time(); start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
seen, ok = set(), []
for i, R in enumerate(gen6w.TIGHT):
    key = json.dumps([r[:3] for r in R[:3]] + [R[3][2]])
    if key in seen: continue
    seen.add(key)
    if i < start: continue
    for r in (0, 1):
        geom, sy = gen6w.tight6(i, bool(r)); gen6w.SYMG[id(geom)] = sy
        if not [x for x in gen6w.build(geom).check() if x[0] != 'no_carrier']: ok.append((i, r))
    if time.time() - t0 > 4.5: print('resume', i + 1); break
else: print('done')
print('distinct so far', len(seen), 'clean', ok)
