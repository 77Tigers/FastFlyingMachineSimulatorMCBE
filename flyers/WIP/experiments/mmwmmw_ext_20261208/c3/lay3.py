"""Layout search for the closed three-tower / three-plate machine (c3), in the (y, z) plane; < 5 s.
Each body is an x-line 'core' with a clamp lane pointing at its host's rod (core + 2 * lane = rod); each tower's
rod is next to its own core.  Score = sum of (y, z) distances of the other required interactions."""
import itertools, random, time, json, sys
HOSTOF = {'P': 'W23', 'Q': 'W01', 'R': 'W45', 'W01': 'W23', 'W23': 'W45', 'W45': 'W01'}
# rigid pulls (host tower -> victim) and hopper last carriers (victim's hopper carried by)
PULL = [('W45', 'P'), ('W23', 'Q'), ('W01', 'R'), ('W45', 'W01'), ('W23', 'W45'), ('W01', 'W23')]
HOP = [('P', 'Q'), ('Q', 'R'), ('R', 'P'), ('W01', 'R'), ('W45', 'P'), ('W23', 'Q')]
L4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
N12 = [(a, b) for a in range(-3, 4) for b in range(-3, 4) if 0 < abs(a) + abs(b) <= 3]
T = time.time(); rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
add = lambda a, b, k=1: (a[0] + k * b[0], a[1] + k * b[1])
D = lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1])
best = []
R = range(-5, 6)
while time.time() - T < 4.0:
    rod = {'W23': (0, 0)}
    c, l = {}, {}
    ok = True
    # W23's victims P, W01 on two sides of rod W23; W23's own core next to it
    sides = rnd.sample(L4, 3)
    for b, s in zip(['P', 'W01'], sides[:2]): l[b] = (-s[0], -s[1]); c[b] = add(rod['W23'], s, 2)
    c['W23'] = add(rod['W23'], rnd.choice(N12))
    for T_, vics in (('W01', ['Q', 'W45']), ('W45', ['R'])):
        pass
    # W01's rod next to W01's core
    rod['W01'] = add(c['W01'], rnd.choice(N12))
    l['W23'] = rnd.choice(L4); rod['W45'] = add(c['W23'], l['W23'], 2)
    # W45 core next to its rod, lane to W01's rod at distance 2
    opts = [(s, lv) for s in N12 for lv in L4 if add(add(rod['W45'], s), lv, 2) == rod['W01']]
    if not opts: continue
    s, lv = rnd.choice(opts); c['W45'] = add(rod['W45'], s); l['W45'] = lv
    for b, h in (('Q', 'W01'), ('R', 'W45')):
        lv = rnd.choice(L4); l[b] = lv; c[b] = add(rod[h], lv, -2)
    cells = list(c.values()) + list(rod.values()) + [add(c[b], l[b]) for b in c]
    if len(set(cells)) < len(cells): continue
    owner = [(c[b], b) for b in c] + [(rod[t], t) for t in rod] + [(add(c[b], l[b]), 'L' + b) for b in c]
    bad = False
    for (p, a), (q, b) in itertools.combinations(owner, 2):
        if a == b or D(p, q) >= 2: continue
        ok_ = (a.startswith('L') and b == HOSTOF.get(a[1:])) or (b.startswith('L') and a == HOSTOF.get(b[1:]))               or (a.startswith('L') and a[1:] == b) or (b.startswith('L') and b[1:] == a)
        if not ok_: bad = True; break
    if bad: continue
    sc0 = sum(D(c[t], rod[t]) for t in rod)
    sc = 2 * sc0 + sum(min(D(rod[a], c[b]), D(c[a], c[b])) for a, b in PULL) + sum(min(D(c[a], c[b]), 9) for a, b in HOP)
    sc += sum(max(abs(v[0]), abs(v[1])) for v in cells) * 0     # compactness tie-break off
    best.append((sc, json.dumps({'core': c, 'lane': l, 'rod': rod})))
best = sorted(set(best))
print(len(best), 'layouts'); [print(b) for b in best[:5]]
