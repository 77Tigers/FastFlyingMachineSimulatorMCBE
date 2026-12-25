"""All ways in which a segment with any word (4 moves in 12 ticks, 105 words, odd ticks too) moves one with any other word alone: words.py   Writes out/words.json: per kind of victim (10 kinds) and source word: {kind+slot: [steps]}.
A step is from the glue beside the piston to the contact, as x counted at even speed: what a loop has to reach back is the sum of its steps."""
import json, itertools, os, collections
from concurrent.futures import ThreadPoolExecutor
import partners as Q
P = Q.P
WORDS = sorted({''.join('1' if t in m else '0' for t in range(12)) for m in itertools.combinations(range(12), 4) if all((b - a) % 12 >= 2 for a, b in zip(m, m[1:] + m[:1]))}, reverse=True)
def least(w): return max(P.turned(w, k) for k in range(12))
def later(v, w):
    """How many ticks w runs later than v, both as their mean at even speed (0..12): only for pairs with the same shape a whole number."""
    return (Q.mean(v) - Q.mean(w)) * 3 % 12
def pair(p):
    v, w = p; got = collections.defaultdict(set)
    if v == w: return p, {}
    for t, kind, contact, ticks in P.options(v, w):
        slot = [i for i in range(12) if v[i] == '1'].index(t) + 1
        for q, by in ticks:
            for who, x in by:
                if who == 's': got[f'{kind}{slot}'].add(round(contact - x + Q.mean(v) - Q.mean(w), 3))
    return p, {k: sorted(s) for k, s in got.items()}
if __name__ == '__main__':
    kinds = sorted({least(w) for w in WORDS}, reverse=True); print(len(WORDS), len(kinds), kinds)
    with ThreadPoolExecutor(8) as pool: got = dict(pool.map(pair, [(v, w) for v in kinds for w in WORDS]))
    json.dump([[v, w, g] for (v, w), g in got.items() if g], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out/words.json'), 'w'))
    for (v, w), g in got.items():
        if sum(any(f'{k}{i}' in g for k in ('push',)) for i in range(1, 5)) == 4: print(v, 'pushed 4x by', w, 'steps', [g[f'push{i}'] for i in range(1, 5)])
