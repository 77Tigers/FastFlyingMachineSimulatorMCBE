"""Copies of the lightest chain (only pushes) next to each other, and nothing else (idea of the user): copies.py MOVES CYCLE CHAINS LENGTH FAR TRIES STEPS SEED
Nobody is behind the last segment of a chain, so it is only pulled: move i by any segment of any copy that begins 2(i + 1) ticks later and is at most FAR places from the back of its own chain. No segment gives more than one move too many. The front ends carry nothing.
Tries random ways (when each copy begins, who pulls); all in out/copies.jsonl."""
import collections, json, os, random, sys; from concurrent.futures import ThreadPoolExecutor; import paths; from paths import HERE, build
m, c, k, length, far, tries, steps, seed = map(int, sys.argv[1:9]); P = c // 2; rnd = random.Random(seed); name = lambda j, i: j * length + i; seen = set(); jobs = []
def one_way():
    begin = [0] + [rnd.randrange(P) for _ in range(k - 1)]; phase = lambda j, i: (begin[j] - 2 * i) % P; extra = collections.Counter(); arrows = collections.Counter()
    for j in range(k):
        for i in range(1, length): arrows[name(j, i), 'push', name(j, i - 1)] = m
        for t in range(m):
            can = [(a, i) for a in range(k) for i in range(min(far + 1, length)) if (a, i) != (j, 0) and phase(a, i) == (phase(j, 0) + t + 1) % P and extra[a, i] < (1 if i < length - 1 else m)]
            if not can: return None
            x = rnd.choice(can); extra[x] += 1; arrows[name(j, 0), 'pull', name(*x)] += 1
    # One flyer: all copies hang together.
    group = list(range(k)); find = lambda a: a if group[a] == a else find(group[a])
    for v, _, s in arrows: group[find(v // length)] = find(s // length)
    if len({find(a) for a in range(k)}) > 1: return None
    return '\n'.join(['word ' + ''.join('1' if (t - 2 * phase(j, i)) % c in range(0, 2 * m, 2) else '0' for t in range(c)) for j in range(k) for i in range(length)] + [f'arrow {v} {w} {s} {n}' for (v, w, s), n in sorted(arrows.items())]) + '\n'
for _ in range(100 * tries):
    t = one_way()
    if t and t not in seen: seen.add(t); jobs.append(t)
    if len(jobs) == tries: break
def one(t):
    f = f'{HERE}/out/copies_{m}_{k}_{length}_{far}_{seed}_{jobs.index(t)}'; open(f + '.t', 'w').write(t); return dict(file=f, text=t, steps=steps, loads=build(f, steps, 1))
with ThreadPoolExecutor(8) as pool: got = list(pool.map(one, jobs))
open(HERE + '/out/copies.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); ok = [r for r in got if r['loads']]; print(len(jobs), 'graphs,', len(ok), 'built'); from collections import Counter
print('PLs', sorted(Counter(max(r['loads']) for r in ok).items()))
for r in sorted(ok, key=lambda r: (max(r['loads']), r['loads'].count(max(r['loads']))))[:4]: l = r['loads']; print(os.path.basename(r['file']), 'PL', max(l), *(l[j * length:(j + 1) * length] for j in range(k)), flush=True)
