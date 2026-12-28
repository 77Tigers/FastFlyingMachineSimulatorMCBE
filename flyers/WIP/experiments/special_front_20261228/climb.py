"""Ruben's steps, literally: takes the lightest fronts of a log that need K moves from outside, puts a segment behind each one that makes those moves, and that needs K - 1 pushes from outside itself; the front pulls it for the rest. climb.py EXE LOG OUT K TOP WAYS STEPS SEEDS JOBS.
Every graph is built from nothing, and also from the blocks of the front with all its segments but the first `fixed`. OUT/log.jsonl; in the graphs the new segment is number 0 and the front follows it, so OUT is the LOG of the next step."""
import itertools, json, os, subprocess, sys, threading; from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import fronts, breed, graphs, next_step
exe, log, out = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]; need, top, most, steps, seeds, jobs = map(int, sys.argv[4:]); os.makedirs(out, exist_ok=True)
space = graphs.Space(exe, 4, 12); best = {}
for r in graphs.rows_of(log):
    if r['loads'] and (r['text'] not in best or next_step.level(r['loads']) < next_step.level(best[r['text']]['loads'])): best[r['text']] = r
jobs_ = []
for r in sorted(best.values(), key=lambda r: next_step.level(r['loads']))[:top]:
    words, arrows = graphs.parse(r['text']); moved = {v for v, _, _ in arrows}; n = len(moved)
    assert moved == set(range(n))
    outside = [(v, k, s) for v, k, s in arrows if s >= n]
    if any(k != 'push' or v for v, k, s in outside): continue
    w = [space.number[x] for x in words[:n]]; back = space.later(w[0], 4); links = {v: {v} for v in range(n)}
    for (v, _, s) in arrows:
        if s < n: links[v].add(s); links[s].add(v)
    ways = []
    for ticks in itertools.combinations(space.moves(back), 4 - (need - 1)):
        for who in itertools.product(*([s for s in range(n) if t in space.by['pull'][w[s], back]] for t in ticks)):
            ways.append((len(set(who)) + sum(len(links[s]) > 3 for s in set(who)) + .1 * sum(who), who, ticks))
    for _, who, ticks in sorted(ways)[:most]:
        up = lambda s: s + 1
        new = {(up(v), k, up(s)): c for (v, k, s), c in arrows.items() if s < n}; new[1, 'push', 0] = need
        for s in who: new[0, 'pull', up(s)] = new.get((0, 'pull', up(s)), 0) + 1
        names = [space.words[back], *words[:n]]
        for t in set(space.moves(back)) - set(ticks): new[0, 'push', len(names)] = 1; names.append(next(space.words[x] for x in space.plain if t in space.by['push'][x, back]))
        for seed in range(1, seeds + 1):
            for held in (False, True): jobs_.append(((names, new), r, n, seed, held))
lock = threading.Lock()
def front(r):  # the lightest of a few builds of it
    path = os.path.join(out, breed.name_of(graphs.parse(r['text']))); made = []
    for seed in range(1, 4):
        if loads := fronts.build(exe, graphs.parse(r['text']), 3 * steps, seed, f'{path}_{seed}'): made.append((next_step.level(loads), seed, loads))
    if made: os.replace(f'{path}_{min(made)[1]}.flyer.txt', path + '.flyer.txt'); r['loads'] = min(made)[2]
with ThreadPoolExecutor(jobs) as pool: list(pool.map(front, {r['text']: r for _, r, *_ in jobs_}.values()))
def one(job):
    (words, arrows), r, n, seed, held = job; graph = words, arrows; name = f'{breed.name_of(graph)}_{seed}_{"fixed" if held else "free"}'; path = os.path.join(out, name)
    if held:  # there the segments keep their numbers: the new one takes the place of what pushed the front
        turn = lambda s: n if s == 0 else s - 1 if s <= n else s
        put = [None] * len(words)
        for s, w in enumerate(words): put[turn(s)] = w
        text = graphs.text((put, {(turn(v), k, turn(s)): c for (v, k, s), c in arrows.items()})) + ''.join(f'fixed {s}\n' for s in range(1, n))
    else: text = graphs.text(graph)
    open(path + '.t', 'w').write(text)
    old = os.path.join(out, breed.name_of(graphs.parse(r['text'])) + '.flyer.txt')
    if held and not os.path.exists(old): return
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(seed), '--builders', '1', '-o', path + '.txt', *(['--from', old] if held else [])], capture_output=True, text=True).stdout
    loads = graphs.loads_in(said)
    if loads and held: loads = [loads[turn(s)] for s in range(len(words))]
    if loads: loads = [l if s <= n else 0 for s, l in enumerate(loads)]
    with lock, open(os.path.join(out, 'log.jsonl'), 'a') as f: f.write(json.dumps(dict(name='fixed' if held else 'free', graph=breed.name_of(graph), text=graphs.text(graph), steps=steps, seed=seed, loads=loads, size=len(words), moves=4, cycle=12, file=None if held else name + '.txt', front=r['loads'])) + '\n')
with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, jobs_))
for kind in ('free', 'fixed'):
    rows = sorted((r for r in graphs.rows_of(os.path.join(out, 'log.jsonl')) if r['name'] == kind), key=lambda r: next_step.level(r['loads']) if r['loads'] else 99)
    print(kind, len(rows), 'builds,', sum(not r['loads'] for r in rows), 'came to nothing')
    for r in rows[:3]: print('  ', r['loads'] and f"{next_step.level(r['loads']):.2f}", r['loads'], 'from the front', r['front'])
