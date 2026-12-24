"""Many different graphs for the best sets of timings: LEARNED=prices.json many.py EXE OUT SECONDS STEPS SEED SETS LOG.jsonl..   With OVER=1 it counts what weighs more than 14 in all, not the average; SIZES=6,7: only sets of so many. Takes the SETS sets of words whose lightest graph so far is the lightest, writes graphs for them with prices
that are shaken more or less, and builds every one that no log has yet. A set gets more turns the lighter its graphs are."""
import sys, os, re, json, random, subprocess, time, collections
from concurrent.futures import ThreadPoolExecutor
import paper as P
over = bool(os.environ.get('OVER'));  # what counts: all that is above 14, or the average
P.exe = os.path.abspath(sys.argv[1]); out = sys.argv[2]; seconds, steps, seed, many = map(int, sys.argv[3:7]); os.makedirs(out, exist_ok=True); began = time.time(); C = P.C
def name(words, arrows):
    """The same for graphs that only differ in the numbers of their segments or in when the clock starts, nearly always."""
    look = [w for w in words]
    for _ in range(4): look = [str(hash((look[v],) + tuple(sorted((k, c, look[s], 'in') for a, k, s, c in arrows if a == v)) + tuple(sorted((k, c, look[a], 'out') for a, k, s, c in arrows if s == v)))) for v in range(len(words))]
    return tuple(sorted(look))
def turns(words, arrows): return min(name([P.turned(w, k) for w in words], arrows) for k in range(0, C, 2))
canon = lambda ws: min(tuple(sorted(P.turned(w, k) for w in ws)) for k in range(0, C, 2)); mean = lambda r: sum(max(0, l - 14) for l in r['loads']) if over else sum(r['loads']) / len(r['loads']); seen, best = set(), {}
for f in sys.argv[7:]:
    for r in map(json.loads, open(f)):
        if not r['loads'] or any(w not in P.NAMES for w in r['words']): continue
        seen.add(turns(r['words'], [tuple(a) for a in r['arrows']])); c = canon(r['words']); best[c] = min(best.get(c, 99), mean(r)) if len(c) in map(int, os.environ.get('SIZES', '2,3,4,5,6,7,8').split(',')) else best.pop(c, 99)
sets = sorted((c for c in best if len(c) in map(int, os.environ.get('SIZES', '2,3,4,5,6,7,8').split(','))), key=best.get)[:many]; rng = random.Random(seed); print('best sets:', ', '.join(f"{' '.join(P.NAMES[w] for w in s)} {best[s]:.1f}" for s in sets[:6])); rows = []; tried = collections.Counter()
def go(i):
    if time.time() > began + seconds: return
    words = list(sets[min(int(rng.expovariate(1 / (many / 3))), len(sets) - 1)]); shake = rng.choice((150, 300, 600, 1200)); saved = P.LEARNED
    got = P.solve(words, None, float(os.environ.get('THINK', 3)), 1, seed * 10 ** 6 + i, limit=99 if rng.random() < .3 else 18, wild=shake); tried['written'] += 1
    if not got: return
    arrows = got[1]; k = turns(words, arrows)
    if k in seen: tried['seen before'] += 1; return
    seen.add(k); p = f'{out}/{seed}_{i}'; open(p + '.t', 'w').write(chr(10).join(['word ' + w for w in words] + [f'arrow {v} {q} {s} {c}' for v, q, s, c in arrows]) + chr(10))
    m = re.search(r'loads \[(.*?)\]', subprocess.run([P.exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', '1', '-o', p + '.flyer'], capture_output=True, text=True).stdout)
    if m: rows.append(dict(name=f'{seed}_{i}', words=words, arrows=arrows, paper=got[0], loads=list(map(int, m[1].split(', ')))))
with ThreadPoolExecutor(13) as pool: list(pool.map(go, range(100000)))
open(out + '/log.jsonl', 'a').write(chr(10).join(map(json.dumps, rows)) + chr(10)); print(dict(tried), len(rows), 'built')
for r in sorted(rows, key=mean)[:10]: print(f'{mean(r):.1f}', r['name'], ' '.join(P.NAMES[w] for w in r['words']), r['loads'], '|', ' '.join(f"{s}{'p' if k == 'push' else 'l'}{v}{'x' + str(c) if c > 1 else ''}" for v, k, s, c in r['arrows']))
