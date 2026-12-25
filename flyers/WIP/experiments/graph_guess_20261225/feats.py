"""A graph as numbers, for the guess: what every arrow does (which moves, who carries its piston when, how far it steps along x) and what every segment has to do. Needs out/options.pkl (options.py)."""
import os, pickle, functools, itertools, collections
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); NAMES, OPT = pickle.load(open(here + '/out/options.pkl', 'rb')); WORDS = sorted(NAMES); INV = {v: k for k, v in NAMES.items()}; C = 12
BASE = {'A': 0, 'K': 1, 'G': 2}
def turned(w, k): return w[k:] + w[:k]
KEYS = {}
@functools.lru_cache(None)
def key(v, s): return KEYS.setdefault(min((turned(v, k), turned(s, k)) for k in range(0, C, 2)), len(KEYS))
for _a, _b in itertools.product(WORDS, WORDS): key(_a, _b)
NKEY = len(KEYS)
@functools.lru_cache(None)
def slots(w):
    """The four moves of a word in order, beginning after its longest rest."""
    k = int(NAMES[w][1]); return {((k + i) % 6) * 2: j for j, i in enumerate({'A': (0, 1, 2, 3), 'K': (0, 1, 2, 4), 'G': (0, 1, 3, 4)}[NAMES[w][0]])}
STAT = 22
@functools.lru_cache(None)
def ways(v, s, kind):
    """tick -> numbers of the piston that makes this move."""
    out = {}
    for t, k, contact, ticks in OPT[v, s]:
        if k != kind: continue
        x = np.zeros(STAT, np.float32); sv, ss = slots(v), slots(s); x[sv[t]] = 1; xs = [p for _, by in ticks for w, p in by if w == 's']; xv = [p for _, by in ticks for w, p in by if w == 'v']
        for q, by in ticks:
            for w, _ in by: x[(4 if w == 's' else 8) + (ss if w == 's' else sv)[q]] += 1 / len(by)
            if len(by) == 1: x[12 if by[0][0] == 's' else 13] += 1
        x[14] = contact - np.mean(xs); x[15] = contact - min(xs); x[16] = contact - max(xs); x[17] = max(xs) - min(xs)
        far = [contact - p for p in xv if abs(contact - p) != 1]; x[18] = len(far) > 0; x[19] = max(map(abs, far), default=0); x[20] = len(set(xs)); x[21] = len(set(xv))
        if t not in out or out[t][17] > x[17]: out[t] = x
    return out
@functools.lru_cache(None)
def shares(v, mine):
    """mine: ((source word, kind, count), ...). Who makes which move, over all ways to share the four moves out: per arrow {tick: weight}, or None if there is none."""
    ticks = sorted(slots(v)); cans = [ways(v, s, k) for s, k, _ in mine]; got = [collections.Counter() for _ in mine]; total = 0
    pool = [i for i, (_, _, c) in enumerate(mine) for _ in range(c)]
    if len(pool) != 4: return None
    for order in set(itertools.permutations(pool)):
        if all(t in cans[i] for t, i in zip(ticks, order)):
            total += 1
            for t, i in zip(ticks, order): got[i][t] += 1
    return [{t: n / total for t, n in g.items()} for g in got] if total else None
@functools.lru_cache(None)
def arrows_in(v, mine):
    sh = shares(v, mine)
    if sh is None: return None
    return np.array([np.concatenate([sum(w * ways(v, s, k)[t] for t, w in g.items()), [c, k == 'pull', len(ways(v, s, k)), len(g)]]) for (s, k, c), g in zip(mine, sh)], np.float32)
EDGE = STAT + 4 + 2; EXTRA = 5; NODE = 3 + 15 + EXTRA
def change_of(words, arrows, old, pw, pa, pl):
    """What a flyer was before, for a build that goes on from it. old: which segment of the parent each one is, or None. Per segment: 1, its load, moves with another partner, jobs won and lost."""
    x = np.zeros((len(words), EXTRA), np.float32); at = {o: j for j, o in enumerate(old) if o is not None}; d = collections.Counter({(v, k, s): c for v, k, s, c in arrows}); mean = float(np.mean(pl)); x[:, 0] = 1
    for j, o in enumerate(old): x[j, 1] = (pl[o] if o is not None else mean) - 15; x[j, 2] = 4 * (o is None or words[j] != pw[o])
    d.subtract({(at.get(v, -1), k, at.get(s, -1)): c for v, k, s, c in pa if v in at})
    for (v, k, s), c in d.items():
        if c > 0: x[v, 2] += c; x[s, 3] += c
        elif c < 0 and s >= 0: x[s, 4] -= c
    return x
def feats(words, arrows, steps=5000, before=None):
    """arrows: (victim, kind, source, count). None if some segment cannot be moved like this. steps: how long the builder works on it. Returns kinds of words, arrows (source, victim, kind of pair), arrow numbers, steps; net.Pack does the rest for many graphs at once."""
    n = len(words); by = collections.defaultdict(list)
    for v, k, s, c in arrows: by[v].append((s, k, c))
    src, dst, kinds, E = [], [], [], []
    for v in range(n):
        mine = sorted(by[v], key=lambda a: (words[a[0]], a[1], a[2])); e = arrows_in(words[v], tuple((words[s], k, c) for s, k, c in mine)) if mine else None
        if e is None: return None
        E.append(e); src += [s for s, _, _ in mine]; dst += [v] * len(mine); kinds += [key(words[v], words[s]) * 2 + (k == 'pull') for s, k, _ in mine]
    E = np.concatenate(E); src, dst = np.array(src), np.array(dst); m = len(src)
    return [BASE[NAMES[w][0]] for w in words], src, dst, np.array(kinds), E, steps, before
