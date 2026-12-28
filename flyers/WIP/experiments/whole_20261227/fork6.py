"""A branch at the lowest push limit that we have (question of the user): fork6.py LENGTH STEPS SEEDS [ONLY i,j]
The PL6 ladder of N2 (ladder.py), and the same where both chains fork: chain A after segment i, chain B after segment j. The side chains are the rest of A and B once more and meet in a tip of their own.
By the counting law only the two segments that fork give one move too many, and the first of each side chain gives one too few."""
import json, os, re, sys, collections; from concurrent.futures import ThreadPoolExecutor
from ladder import STEP; from paths import build, HERE
def text(L, i=None, j=None):
    word = lambda n, late: ''.join('1' if t in {(m + late + 4 * ((n - 1) // 4)) % 8 for m in STEP[(n - 1) % 4]} else '0' for t in range(8)); words, arrows = ['10001000'], []; add = lambda w: words.append(w) or len(words) - 1
    def link(a, b): arrows.extend([f'arrow {b} push {a} 1', f'arrow {a} pull {b} 1'])
    ends, chains = [], []
    for k in (0, 1):
        last, line = 0, [0]
        for n in range(1, L + 1): s = add(word(n, 4 * k)); link(last, s); last = s; line.append(s)
        ends.append(last); chains.append(line)
    tip = add(words[0]); [link(e, tip) for e in ends]
    if i is not None:
        ends = []
        for k, at in ((0, i), (1, j)):
            last = chains[k][at]
            for n in range(at + 1, L + 1):
                s = add(word(n, 4 * k)); arrows.append(f'arrow {s} push {last} 1')
                if last != chains[k][at]: arrows.append(f'arrow {last} pull {s} 1')
                last = s
            ends.append(last)
        tip = add(words[0]); [link(e, tip) if e not in (chains[0][i], chains[1][j]) else arrows.append(f'arrow {tip} push {e} 1') for e in ends]
    return '\n'.join(f'word {w}' for w in words) + '\n' + '\n'.join(arrows) + '\n', chains
if __name__ == '__main__':
    L, steps, seeds = map(int, sys.argv[1:4]); ways = [(None, None)] + [(i, j) for i in range(1, L + 1) for j in range(i, L + 1)]
    if len(sys.argv) > 4: ways = [(None, None) if x == '-' else tuple(map(int, x.split(','))) for x in sys.argv[4:]]
    def one(a): (i, j), s = a; t, ch = text(L, i, j); f = f'{HERE}/out/fork6_{L}_{i}_{j}'; open(f + '.t', 'w').write(t); return dict(file=f, at=(i, j), steps=steps, seed=s, forks=[] if i is None else [ch[0][i], ch[1][j]], loads=build(f, steps, s))
    with ThreadPoolExecutor(12) as pool: got = list(pool.map(one, [(w, s) for w in ways for s in range(int(os.environ.get('FIRST', 1)), int(os.environ.get('FIRST', 1)) + seeds)]))
    open(HERE + '/out/fork6.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); by = collections.defaultdict(list); [by[r['at']].append(r) for r in got if r['loads']]
    for at, rs in sorted(by.items(), key=lambda x: (x[0] != (None, None), min(max(r['loads']) for r in x[1]), sum(sum(max(0, y - 6) for y in r['loads']) for r in x[1])))[:9]: b = min(rs, key=lambda r: (max(r['loads']), r['loads'].count(max(r['loads'])))); print(at, 'segments', len(b['loads']), 'PLs', sorted(max(r['loads']) for r in rs), 'at best', b['loads'].count(max(b['loads'])), 'at', max(b['loads']), 'forks', [b['loads'][s] for s in b['forks']], b['loads'], flush=True)
