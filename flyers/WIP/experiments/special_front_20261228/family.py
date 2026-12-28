"""All fronts of LADDERS equal ladders of LONG segments, each half a cycle after the one before, whose back segments give PUSHES pushes each to the first segment of their own ladder: family.py EXE OUT LADDERS LONG PUSHES STEPS SEEDS JOBS [MOST].
The first segment gets its other moves as pulls by anybody within two of it, in its own ladder or in one beside it; every other segment is pushed by the one behind it and pulled once by the one in front. The back is pulled once by the front, in every possible way, and three times from outside.
OUT/log.jsonl, OUT/*.txt; graphs that are known already get more builds. MOST: only so many of the lightest that are known, with these steps and seeds."""
import itertools, json, os, subprocess, sys, threading; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import breed, graphs, next_step


def piece(space, ladders, long, own, back):
    """The graph. own: {move of the first segment: (which ladder further, segment)} or 'push'; back: (move, segment of its own or the next ladder)."""
    unit = long + 1; word = lambda b, i: space.later(space.root, 6 * b - 4 * i)
    words, arrows, outside = [word(b, i) for b in range(ladders) for i in range(unit)], {}, []
    add = lambda v, kind, s: arrows.__setitem__((v, kind, s), arrows.get((v, kind, s), 0) + 1)
    for b in range(ladders):
        at = lambda c, i: (b + c) % ladders * unit + i
        for how in own.values(): add(at(0, 1), *(('push', at(0, 0)) if how == 'push' else ('pull', at(*how))))
        for i in range(2, unit):
            for _ in range(3 if i < long else 4): add(at(0, i), 'push', at(0, i - 1))
            if i < long: add(at(0, i), 'pull', at(0, i + 1))
        add(at(0, 0), 'pull', at(*back[1])); start = 6 * b
        for t in {0, 2, 4, 6} - {back[0]}:
            outside.append((at(0, 0), next(w for w in space.plain if (t + start) % 12 in space.by['pull'][w, words[at(0, 0)]])))
    for v, w in outside: arrows[v, 'pull', len(words)] = 1; words.append(w)
    return [space.words[w] for w in words], arrows


def all_of(space, ladders, long, pushes):
    space.root = next(w for w in space.plain if space.words[w].startswith('1010101'))
    first, root = space.later(space.root, -4), space.root; word = lambda b, i: space.later(space.root, 6 * b - 4 * i)
    beside = sorted({0, 1, ladders - 1}) if ladders > 1 else [0]
    ticks = [t for t in range(0, 12, 2) if t in space.moves(first)]
    can = lambda t, v: [(c, i) for c in beside for i in range(1, long + 1) if (c or i > 1 or v == root) and t in space.by['pull'][word(c, i), v] and i <= 3]
    for pushed in itertools.combinations(ticks, pushes):
        if any(t not in space.by['push'][root, first] for t in pushed): continue
        rest = [t for t in ticks if t not in pushed]
        for who in itertools.product(*(can(t, first) for t in rest)):
            for t in space.moves(root):
                for s in can(t, root):
                    yield piece(space, ladders, long, {**{t: 'push' for t in pushed}, **dict(zip(rest, who))}, (t, s))


if __name__ == '__main__':
    exe, out = os.path.abspath(sys.argv[1]), sys.argv[2]; ladders, long, pushes, steps, seeds, jobs = map(int, sys.argv[3:9]); os.makedirs(out, exist_ok=True)
    space, lock, log = graphs.Space(exe, 4, 12), threading.Lock(), f'{out}/log.jsonl'
    if len(sys.argv) > 9:
        best = {}
        for r in graphs.rows_of(log):
            if r['loads'] and r['family'] == [ladders, long, pushes]: best[r['text']] = min(best.get(r['text'], 99), next_step.level(r['front']))
        texts = sorted(best, key=best.get)[:int(sys.argv[9])]
    else: texts = sorted({graphs.text(g): 0 for g in all_of(space, ladders, long, pushes) if graphs.whole(g)})
    print(len(texts), 'graphs', flush=True); done = {(r['text'], r['steps'], r['seed']) for r in graphs.rows_of(log)}
    def one(job):
        seed, text = job
        if (text, steps, seed) in done: return
        words, _ = graphs.parse(text); name = f'{breed.name_of(graphs.parse(text))}_{steps}_{seed}'; path = f'{out}/{name}'; open(path + '.t', 'w').write(text)
        loads = graphs.loads_in(subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(seed), '--builders', '1', '-o', path + '.txt'], capture_output=True, text=True).stdout)
        n = ladders * (long + 1); front = loads and [l for v, l in enumerate(loads[:n]) if v % (long + 1)]
        if not loads or next_step.level(front) > 13:
            for end in ('.t', '.txt'):
                if os.path.exists(path + end): os.remove(path + end)
        with lock: open(log, 'a').write(json.dumps(dict(name='family', family=[ladders, long, pushes], graph=name.split('_')[0], text=text, steps=steps, seed=seed, loads=loads, front=front, back=loads and loads[:n:long + 1], size=len(words), moves=4, cycle=12)) + '\n')
    # Of 8 seeds the builder looks for symmetric flyers with four, and for ladders of equal segments with two of those: the other two are the good ones here.
    with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, [(8 * (k // 2) + 2 + k % 2, t) for k in range(seeds) for t in texts]))
    rows = sorted((next_step.level(r['front']), r['graph'], r['steps'], r['seed'], sorted(r['front'], reverse=True), r['back']) for r in graphs.rows_of(log) if r['loads'] and r['family'] == [ladders, long, pushes])
    for y, *rest in rows[:4]: print(f"{y:.2f}", *rest)
