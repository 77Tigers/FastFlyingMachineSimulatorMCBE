"""Build the full design from a PHASE=3 state and check it: python assemble13.py NA PAT OUT.pkl  (env CORNERS)"""
import sys, os, pickle, collections, route13
NA, pat, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
d, g, cen = route13.full(NA, pat)
st = pickle.load(open(f'work/s_{NA}_{pat}_{os.environ.get("CORNERS", "")}.pkl', 'rb'))
for b, cs in st['sol'].items():
    for c in cs: d.bodies[b].cells[c] = ('G',)
e = d.check(); print('bodies with cells', len(st['sol']), collections.Counter(x[0] for x in e), e[:4])
d.report(); pickle.dump(d, open(out, 'wb'))
