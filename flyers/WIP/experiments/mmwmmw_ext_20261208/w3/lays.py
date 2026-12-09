"""random error-free base layouts for w3 (P at origin, lane +y): python lays.py N seed"""
import sys, random, json, os
N, seed = int(sys.argv[1]), int(sys.argv[2]); rnd = random.Random(seed)
lanes = [[1, 0], [-1, 0], [0, 1], [0, -1]]
out = []
while len(out) < N:
    q = [rnd.randint(-4, 4), rnd.randint(-4, 4)]; r = [rnd.randint(-4, 4), rnd.randint(-4, 4)]
    D = lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1])
    if not all(2 <= D(a, b) <= 5 for a, b in ((q, [0, 0]), (r, [0, 0]), (q, r))): continue
    lay = {'P': [[0, 0], [1, 0]], 'Q': [q, rnd.choice(lanes)], 'R': [r, rnd.choice(lanes)]}
    os.environ['W3LAY'] = json.dumps(lay)
    import importlib, w3; importlib.reload(w3)
    try: d = w3.build([]).d
    except ValueError: continue
    if w3.errs(d): continue
    out.append(lay)
for l in out: print(json.dumps(l))
