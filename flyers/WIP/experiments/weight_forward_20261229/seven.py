"""Where are the blocks too many for PL13? seven.py: all graphs of the database with a PL14 flyer at 3.33 bps, the lightest build of each. Per segment what it does, and how often such a segment is above 13."""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, '..', '..', '..', 'data')); import builds
import networkx as nx
best = {}
for (w, a), l, h in builds.Builds().rows(3.33):
    if max(l) == 14 and len(l) == len(w):
        k = json.dumps([w, sorted(map(str, a.items()))]); 
        if k not in best or sum(x > 13 for x in l) < sum(x > 13 for x in best[k][1]): best[k] = ((w, a), l)
kinds, heavy, order = collections.Counter(), collections.Counter(), collections.Counter(); n7 = 0
for (w, a), l in best.values():
    if sum(x > 13 for x in l) != 7: continue
    n7 += 1; D = nx.DiGraph(); D.add_nodes_from(range(len(w))); D.add_edges_from((s, v) for v, _, s in a); loop = max(nx.strongly_connected_components(D), key=len); rows = []
    for i in range(len(w)):
        got = collections.Counter(); gave = collections.Counter(); near = set()
        for (v, k, s), m in a.items():
            if v == i: got[k] += m; near.add(s)
            if s == i: gave[k] += m; near.add(v)
        kind = (f"got {got['push']} push {got['pull']} pull", f"makes {gave['push']} push {gave['pull']} pull", f'{len(near)} partners', 'loop' if i in loop and len(loop) > 1 else 'after it')
        kinds[kind] += 1; heavy[kind] += l[i] > 13; order[kind[3]] += l[i] > 13; rows.append((l[i], kind))
    if n7 <= 3: print(len(w), 'segments, loop of', len(loop), *[f'\n   {x} {" | ".join(k)}' for x, k in sorted(rows, reverse=True)[:9]])
print(n7, 'graphs;', dict(order))
for k, n in kinds.most_common(28): print(f'{n:4} x {" | ".join(k):62} above 13: {heavy[k]}')
