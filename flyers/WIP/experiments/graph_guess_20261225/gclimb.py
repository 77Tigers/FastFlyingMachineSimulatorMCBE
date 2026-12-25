"""Climbs to lighter flyers by small changes to the graph, as climb.py of five_directions, but the guess picks the change: gclimb.py DIR SECONDS STEPS SEED LOOK [FLYER..]
Of LOOK changed graphs it builds only the one that one member of the guess, drawn anew each time, likes best (LOOK 1: any, the blind climb). Goes on from what is in DIR; two builds at a time. KEEP flyers with different graphs are kept.
GROW=0.1: how often a segment is added (up to MOST segments) or leaves. EACH=3: so many of one family at most. AWAY=1: never into a family of known_families.json (family.py). Every build goes to DIR/log.jsonl."""
import sys, os, re, json, random, time, math, pickle, glob, collections, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import feats as F, hunt, bank, family
from hunt import name, cost, fine, change, grow, chain, twin
KEEP = int(os.environ.get('KEEP', 12)); EACH = int(os.environ.get('EACH', 99)); GROW = float(os.environ.get('GROW', .1)); MOST = int(os.environ.get('MOST', 12)); worth = lambda l: float(np.sum(1.7 ** (np.maximum(np.asarray(l, float), 14) - 14) - 1) + .02 * len(l) + .01 * np.sum(l) / len(l))
def value(w, a, l):
    """SUM=1: all that is above 14 counts the same, and a little the loop. LOOP=1: also how light the loop of pushes is by itself, as weight can perhaps go from the arm to the others, but never out of the loop."""
    if os.environ.get('SUM'): return float(sum(max(0, x - 14) for x in l) + .1 * max([-7, *(sum(l[x] - 14 for x in L) for L in family.loops(w, a))]) + .02 * max(l) + .003 * sum(l))
    if not os.environ.get('LOOP'): return worth(l)
    return .6 * worth(l) + .4 * max([-7, *(sum(l[x] - 14 for x in L) for L in family.loops(w, a))])
def child(w, a, l, rng):
    r = rng.random()
    if r < GROW and len(w) < MOST: g = rng.choice((chain, grow, twin, twin))(w, a, rng); return g and (*g, [*range(len(w)), None])
    if r < 1.6 * GROW and len(w) > 3:  # one goes, its jobs to others
        x = rng.randrange(len(w)); old = [i for i in range(len(w)) if i != x]; at = {i: j for j, i in enumerate(old)}; new = collections.Counter(); w2 = [w[i] for i in old]
        for v, k, s, c in a:
            if v == x: continue
            for _ in range(c):
                if s == x: some = [(q, at[y]) for _, q, y, _ in a if _ is not None and y not in (x, v)] + [(q, y) for y in range(len(w2)) if y != at[v] for q in hunt.KIND[w[v], w2[y]]]; some = [(q, y) for q, y in some if y != at[v] and q in hunt.KIND[w[v], w2[y]]]
                else: some = [(k, at[s])]
                if not some: return None
                q, y = rng.choice(some); new[at[v], q, y] += 1
        a2 = [(*k, c) for k, c in sorted(new.items())]; return (w2, a2, old) if fine(w2, a2) else None
    g = change(w, a, rng, l); return g and (*g, list(range(len(w))))
def four(w, a):
    """ONLY=4: one loop of pushes, of four segments, two of them at the same time (ONLY=5: of five; ONLY=0: no loop of pushes)."""
    L = family.loops(w, a)
    if os.environ['ONLY'] == '0': return not L
    return len(L) == 1 and len(L[0]) == int(os.environ['ONLY']) and len({w[x] for x in L[0]}) == 3
def far(f):
    """REACH=4.5: a block and a bit too many for every block that a segment of the loop reaches further than that."""
    if not os.environ.get('REACH'): return 0
    import profiles; _, r = profiles.profile(f); return 1.2 * max(0, max(map(abs, r.values()), default=0) - float(os.environ['REACH']))
def families(names): return {tuple(tuple(tuple(x) for x in L) for L in f) for f in json.load(open(hunt.here + '/known_families.json'))} if names else set()
if __name__ == '__main__':
    out = sys.argv[1]; seconds, steps, seed, look = float(sys.argv[2]), *map(int, sys.argv[3:6]); os.makedirs(out, exist_ok=True); rng = random.Random(seed + int(time.time())); state = out + '/state.json'; pool = json.load(open(state)) if os.path.exists(state) else []; log = open(out + '/log.jsonl', 'a'); tried = {tuple(json.loads(l)['key']) for l in open(out + '/log.jsonl')}; done = [len(tried)]; away = families(os.environ.get('AWAY')); lock = threading.Lock()
    for f in sys.argv[6:]: w, a, l = bank.graph(f); ok = l and all(max(v, s) < len(w) for v, _, s, _ in a); pool.append([value(w, a, l) + far(f), f, w, a, l]) if ok and (not os.environ.get('ONLY') or os.environ.get('START') or four(w, a)) else None
    G = pickle.load(open(os.environ.get('MODEL', hunt.OUT + '/model.pkl'), 'rb')) if look > 1 else None; end = time.time() + seconds; guess = []; start = done[0]
    def pick():
        """A changed graph to build next: what it comes from, the graph, the guess."""
        pool.sort(key=lambda p: p[0]); _, f, w, a, l = pool[min(int(rng.expovariate(2.5 / len(pool))), len(pool) - 1)]; a = [tuple(x) for x in a]; kids = {}
        for _ in range(3000):
            g = child(w, a, l, rng)
            if not g or F.feats(*g[:2]) is None: continue
            key = name(*g[:2])
            if key in tried or key in kids or away and family.family(*g[:2]) in away or os.environ.get('ONLY') and not four(*g[:2]): continue
            kids[key] = g
            if len(kids) >= look: break
        if not kids: return None
        keys = list(kids); i = 0; mine = None
        if G:
            P = G.loads([F.feats(w, a, steps, F.change_of(w, a, range(len(w)), w, a, l))] + [F.feats(*kids[q][:2], steps, F.change_of(*kids[q], w, a, l)) for q in keys]); m = rng.randrange(len(P[0])); told = []
            # the change of the guess, on top of what the parent really weighs
            for q, p in zip(keys, P[1:]): old = kids[q][2]; told.append([p[m][j] + (l[i] - P[0][m][i] if i is not None else np.mean(l) - P[0][m].mean()) for j, i in enumerate(old)])
            i = min(range(len(keys)), key=lambda i: value(*kids[keys[i]][:2], told[i])); mine = told[i]
        tried.add(keys[i]); return f, w, a, l, kids[keys[i]], keys[i], mine
    def work(j):
        global pool
        while time.time() < end:
            with lock: got = pick(); done[0] += 1; number = done[0]; s = rng.randrange(1000)
            if not got: continue
            f, w, a, l, g, key, mine = got; p = f'{out}/{int(time.time() * 100)}{j}.flyer'
            if not os.path.exists(f): continue
            got = hunt.build(g[0], g[1], steps, s, p, f)
            extra = far(p) if got else 0
            with lock:
                log.write(json.dumps(dict(key=key, words=g[0], arrows=g[1], loads=got, steps=steps, parent=l, old=g[2], pw=w, pa=a, guess=mine and [round(float(x), 2) for x in mine])) + '\n'); log.flush()
                if got is None: continue
                if mine: guess.append((worth(mine), worth(got)))
                c = value(g[0], g[1], got) + extra
                if c < min(q[0] for q in pool): print(f'build {number}: {c:.2f}', 'too many', sum(max(0, x - 14) for x in got), got, os.path.basename(p), flush=True)
                pool.append([c, p, g[0], g[1], got]); pool.sort(key=lambda q: q[0]); same = [name(q[2], [tuple(x) for x in q[3]]) for q in pool]; pool = [q for i, q in enumerate(pool) if same[i] not in same[:i]]
                # not all of one family
                per = collections.Counter(); keep = []
                for q in pool:
                    fam = family.family(q[2], [tuple(x) for x in q[3]]); per[fam] += 1
                    if per[fam] <= EACH and len(keep) < KEEP: keep.append(q)
                    elif q[1].startswith(out) and os.path.exists(q[1]): os.remove(q[1])
                pool = keep; json.dump(pool, open(state, 'w'))
    with ThreadPoolExecutor(2) as ex: list(ex.map(work, (0, 1)))
    print(done[0] - start, 'builds; pool', *[(round(q[0], 2), q[4]) for q in pool[:4]])
    if len(guess) > 5: print('guess and build go together', np.corrcoef(*np.log(np.maximum(np.array(guess).T, .1)))[0, 1].round(2))
