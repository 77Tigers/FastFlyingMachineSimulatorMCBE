"""Strange restraints, to see where the predictions are wrong. strange.py predict EXE SECONDS [TASK..] | build EXE SEEDS POLISH [TASK..] | show
predict: for every task and speed, looks for a graph that keeps to the restraint, by the estimate alone (small random changes, words in which all moves come in a row), and writes the three best with what they should weigh into predictions.json. build: builds those, nothing else, and polishes the best build. show: said against built.
Any speed: which segment can push or pull which move of which other one comes from `graph-construct options`."""
import collections, json, math, os, random, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225'))
import screen
SPEEDS = {'2.5': (2, 8), '3': (3, 10), '3.33': (4, 12)}
# A graph here: words (numbers into W) and, per segment, {tick of a move: (kind, source)}. A restraint says how many things are wrong.
def kinds(j): return [j[t][0] for t in sorted(j)]
def in_order(g, W, i): w = W[g[0][i]]; s = next(t for t in range(len(w)) if w[t] == 'm' and w[t - 2] != 'm'); return [g[1][i][t][0] for t in sorted(g[1][i], key=lambda t: (t - s) % len(w))]
def gives(g): c = collections.Counter(s for j in g[1] for _, s in j.values()); return [c[i] for i in range(len(g[0]))]
TASKS = {
    'free': lambda g, W: 0,
    'pushed as often as pulled': lambda g, W: sum(abs(k.count('push') - k.count('pull')) - len(k) % 2 for k in map(kinds, g[1])),
    'push and pull in turns': lambda g, W: sum(sum(a == b for a, b in zip(o, o[1:])) for o in (in_order(g, W, i) for i in range(len(g[0])))),
    'moved by one only': lambda g, W: sum(len({s for _, s in j.values()}) - 1 for j in g[1]),
    'every move by another one': lambda g, W: sum(len(j) - len({s for _, s in j.values()}) for j in g[1]),
    'gives as much as it gets': lambda g, W: sum(abs(x - len(j)) for x, j in zip(gives(g), g[1])) / 2,
    'nobody moves who moves it': lambda g, W: sum(any(s2 == i for _, s2 in g[1][s].values()) for i, j in enumerate(g[1]) for s in {s for _, s in j.values()}) / 2,
    'one pushes five': lambda g, W: max(0, 5 - max(len({i for i, j in enumerate(g[1]) if ('push', s) in j.values()}) for s in range(len(g[0])))),
}
def table(exe, m, C, rests=1):
    d = json.loads(subprocess.run([exe, 'options', str(m), str(C), str(rests), *(['even'] if C % 2 == 0 else [])], capture_output=True, text=True, check=True).stdout); can = collections.defaultdict(set)
    for o in d['options']:
        if o['power'] or o['own'] is not None: can[o['y'], o['t']].add((o['kind'], o['x']))
    return d['words'], can
def as_graph(g, W): a = collections.Counter((v, k, s) for v, j in enumerate(g[1]) for k, s in j.values()); return [W[w].replace('m', '1').replace('.', '0') for w in g[0]], dict(a)
def fill(words, i, t, W, can, rng):
    who = [(k, s) for s in range(len(words)) if s != i for k, x in can[words[i], t] if x == words[s]]; return rng.choice(who) if who else None
def ticks(W, w): return [t for t, c in enumerate(W[w]) if c == 'm']
def change(g, W, can, rng):
    words, jobs = list(g[0]), [dict(j) for j in g[1]]; n = len(words); r = rng.random()
    if r < .12 and n < 14: words.append(rng.randrange(len(W))); jobs.append({})
    elif r < .22 and n > 3:
        i = rng.randrange(n); del words[i], jobs[i]; jobs = [{t: (k, s - (s > i)) for t, (k, s) in j.items() if s != i} for j in jobs]
    elif r < .32: i = rng.randrange(n); words[i] = rng.randrange(len(W)); jobs[i] = {}; jobs = [{t: (k, s) for t, (k, s) in j.items() if s != i} for j in jobs]
    else:
        for _ in range(rng.choice((1, 1, 2, 3))):
            i = rng.randrange(n); t = rng.choice(ticks(W, words[i])); new = fill(words, i, t, W, can, rng)
            if new: jobs[i][t] = new
            if new and rng.random() < .3:  # the same one for all that it can do
                for u in ticks(W, words[i]):
                    if new in [(k, new[1]) for k, x in can[words[i], u] if x == words[new[1]]]: jobs[i][u] = new
    for i in range(len(words)):
        for t in ticks(W, words[i]):
            if t not in jobs[i]:
                new = fill(words, i, t, W, can, rng)
                if not new: return None
                jobs[i][t] = new
    return words, jobs
def climb(exe, task, m, C, seconds, seed):
    W, can = table(exe, m, C); rng = random.Random(seed); end = time.time() + seconds; wrong = TASKS[task]; seen = {}
    def value(g):
        a = as_graph(g, W); k = screen.text(a)
        if k not in seen: seen[k] = (screen.estimate(exe, a) if screen.whole(a) else 60, wrong(g, W), g)
        return seen[k][0] + 4 * seen[k][1]
    now = None
    while now is None:
        words = [rng.randrange(len(W)) for _ in range(rng.randint(5, 8))]; now = change((words, [{} for _ in words]), W, can, rng)
    v = value(now); began = time.time()
    while time.time() < end:
        g = change(now, W, can, rng)
        if g is None: continue
        if wrong(g, W) > wrong(now, W) + 1: continue
        x = value(g); heat = .8 * (1 - (time.time() - began) / seconds) + .03
        if x < v or rng.random() < math.exp((v - x) / heat): now, v = g, x
    return sorted([(e, screen.text(as_graph(g, W))) for e, bad, g in seen.values() if bad == 0 and e < 50])[:3], len(seen)
def read(text): L = [l.split() for l in text.splitlines()]; return [p[1] for p in L if p[0] == 'word'], {(int(p[1]), p[2], int(p[3])): int(p[4]) for p in L if p[0] == 'arrow'}
def main():
    path, built = os.path.join(here, 'predictions.json'), os.path.join(here, 'built.json'); P = json.load(open(path)) if os.path.exists(path) else {}; B = json.load(open(built)) if os.path.exists(built) else {}; what = sys.argv[1]
    if what == 'predict':
        exe, seconds, some = os.path.abspath(sys.argv[2]), float(sys.argv[3]), sys.argv[4:] or list(TASKS); jobs = [(t, s, seed) for t in some for s in SPEEDS if f'{t} | {s}' not in P for seed in (1, 2)]
        with ThreadPoolExecutor(6) as pool: got = dict(zip(jobs, pool.map(lambda j: climb(exe, j[0], *SPEEDS[j[1]], seconds, j[2]), jobs)))
        for t, s in dict.fromkeys((t, s) for t, s, _ in jobs): P[f'{t} | {s}'] = [dict(said=round(e, 2), text=x) for e, x in sorted({(e, x) for seed in (1, 2) for e, x in got[t, s, seed][0]})[:3]]; print(f'{t} | {s}:', [(p['said'], p['text'].count('word')) for p in P[f'{t} | {s}']], [got[t, s, seed][1] for seed in (1, 2)], 'graphs looked at', flush=True)
        json.dump(P, open(path, 'w'), indent=1)
    if what == 'build':
        exe, seeds, polish, some = os.path.abspath(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5:]
        for key, L in P.items():
            if key in B or some and not any(key.startswith(t) for t in some): continue
            def one(job): i, s = job; f = os.path.join(here, 'out', re.sub(r'\W+', '_', key) + f'_{i}_{s}'); return i, s, f, screen.build(exe, read(L[i]['text']), 40000, s, f)
            with ThreadPoolExecutor(3) as pool: got = [r for r in pool.map(one, [(i, s) for i in range(len(L)) for s in range(1, seeds + 1)]) if r[3]]
            out = [[r[3] for r in got if r[0] == i] for i in range(len(L))]; best = min(got, key=lambda r: screen.worth(r[3])) if got else None; after = None
            if best: said = subprocess.run([exe, 'explore', best[2] + '.flyer', polish, '1', best[2] + 'p.flyer', '--same'], capture_output=True, text=True).stdout; m = re.findall(r'loads \[(.*?)\]', said); after = [int(x) for x in m[-1].split(',')] if m else best[3]
            B[key] = dict(built=out, polished=after); json.dump(B, open(built, 'w'), indent=1); print(key, 'said', [p['said'] for p in L], 'PLs', [sorted(map(max, o)) for o in out], 'polished', after and sorted(after, reverse=True), flush=True)
    if what in ('show', 'build'):
        print(f'{"task":28}' + ''.join(f'{s + " bps":>26}' for s in SPEEDS) + '   (said, built best, polished)')
        for t in TASKS: print(f'{t:28}' + ''.join(f'{(lambda p, b: f"{p[0]["said"]:.1f}  {min(map(max, sum(b["built"], []))) if b and sum(b["built"], []) else "-"}  {max(b["polished"]) if b and b["polished"] else "-"}" if p else "none")(P.get(f"{t} | {s}"), B.get(f"{t} | {s}")):>26}' for s in SPEEDS))
if __name__ == '__main__': main()
