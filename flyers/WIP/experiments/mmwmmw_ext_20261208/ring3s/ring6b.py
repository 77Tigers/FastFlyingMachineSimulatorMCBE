"""ring6 with a size estimate: each ring link's leftover needs get their cheapest pad (Manhattan distance to the
carrier's glue, from links_v_r.json); a body's estimate = 13 core cells + the distances of its distinct pads.
Takes the top K links per table (by free coverage), enumerates closing chains, ranks by the max body estimate,
checks the best with the full checker and writes ring6b_clean.json.   python ring6b.py [K] [TOP]   (< 5 s)"""
import sys, json, time, itertools
import ring6
t0 = time.time()
K = int(sys.argv[1]) if len(sys.argv) > 1 else 40
TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 60
L = {}
for v in range(3):
    for r in range(4):
        ls = json.load(open('links_%d_%d.json' % (v, r)))['links']
        ls.sort(key=lambda l: -(len(l['cv']) + len(l['cw'])))
        L[(v, r)] = ls[:K]
def pads(opts):
    """opts: {need: [[x,y,z,dist], ...]} -> {need: best (cell, dist)}"""
    return {n: min(((tuple(o[:3]), o[3]) for o in os_), key=lambda t: t[1]) for n, os_ in opts.items() if os_}
def est(links):
    # body n: carrier of X_{n-1}'s needs via links[n-1] (as W: kv) and of X_{n+1}'s needs via links[n] (as V: kw);
    # a need may be covered by either of its two ring links -> take the cheaper.
    need_opts = {}
    for n in range(3):
        l = links[n]                      # link X_n -> X_{n+1}
        for nd, o in l['kv'].items():     # X_n's need, carrier X_{n+1}
            need_opts.setdefault((n, nd), []).extend((((n + 1) % 3, tuple(c[:3])), c[3]) for c in o)
        for nd, o in l['kw'].items():     # X_{n+1}'s need, carrier X_n
            need_opts.setdefault(((n + 1) % 3, nd), []).extend(((n, tuple(c[:3])), c[3]) for c in o)
    # a need is free if either link covers it from the cores
    free = set()
    for n in range(3):
        l = links[n]
        free |= {(n, '%s@%d' % tuple(x)) for x in l['cv']} | {((n + 1) % 3, '%s@%d' % tuple(x)) for x in l['cw']}
    chosen = {}
    for key, o in need_opts.items():
        if key in free: continue
        if not o: return 99
        (cell, dd) = min(o, key=lambda t: t[1]); chosen[cell] = dd
    size = [13] * 3
    for (b, c), dd in chosen.items(): size[b] += dd
    return max(size)
cands = []
for r0, r1 in itertools.product(range(4), repeat=2):
    r2 = (2 - r0 - r1) % 4
    for l0 in L[(0, r0)]:
        for l1 in L[(1, r1)]:
            o, p = ring6.build([(l0['s'], r0), (l1['s'], r1)])
            for l2 in L[(2, r2)]:
                s2 = ring6.rotv(l2['s'], o[2])
                end = tuple(a + b for a, b in zip(p[2], s2))
                if end[0] != 0 or end[1] % 2 or end[2] % 2: continue
                cands.append((est([l0, l1, l2]), o, p, (0, -end[1] // 2, -end[2] // 2), (l0['s'], r0), (l1['s'], r1), (l2['s'], r2)))
    if time.time() - t0 > 3.0: print('enum cap'); break
cands.sort(key=lambda c: c[0])
print(len(cands), 'chains; best estimates', [c[0] for c in cands[:12]], '%.1fs' % (time.time() - t0))
clean = []
for c in cands[:TOP]:
    d = ring6.design(c[1], c[2], c[3]); e = d.check()
    if any(x[0] != 'no_carrier' for x in e): continue
    clean.append({'o': c[1], 'p': c[2], 'shift': c[3], 'links': [c[4], c[5], c[6]], 'est': c[0],
                  'uncovered': sum(x[0] == 'no_carrier' for x in e)})
    if time.time() - t0 > 4.6: break
json.dump(clean, open('ring6b_clean.json', 'w'))
print(len(clean), 'clean; estimates', [c['est'] for c in clean[:10]], '%.1fs' % (time.time() - t0))
