"""Who makes the last pull: last_pull.py EXE OUT LOG COUNT SEEDS JOBS. For the COUNT best graphs of a log of `backfor.py 3` (one pull per back segment from outside): every way to let one segment of the flyer make it, the same way on both sides, each built from nothing and from the blocks of the piece. Lines go to OUT/log.jsonl."""
import concurrent.futures, json, os, shutil, sys, time
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, next_step
exe, out, log, count, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], *map(int, sys.argv[4:7])
os.makedirs(out, exist_ok=True); space = graphs.Space(exe, 4, 12)
rows = sorted((r for r in graphs.rows_of(log) if r['loads']), key=lambda r: next_step.level(r['loads']))
best = {}
for r in rows: best.setdefault(r['graph'], r)
todo = []
for r in list(best.values())[:count]:
    piece = next((os.path.join(os.path.dirname(log), 'flyers', x['flyer']) for x in rows if x['graph'] == r['graph'] and x['flyer']), None)
    words, arrows = graphs.parse(r['text']); n, half = len(words), len(words) // 2
    # The pull that comes from furthest ahead is the one that was outside.
    def deep(s): return s % half
    old = {b: max((s for (v, k, s) in arrows if v == b and k == 'pull'), key=lambda s: (deep(s), s)) for b in (0, half)}
    for to in range(n):
        if to % half == 0: continue
        made = dict(arrows)
        for b in (0, half):
            made[b, 'pull', old[b]] -= 1
            if not made[b, 'pull', old[b]]: del made[b, 'pull', old[b]]
            key = b, 'pull', (to + b) % n; made[key] = made.get(key, 0) + 1
        if not space.inner((words, made)): continue
        for s in range(seeds):
            todo.append((r['graph'], to, (words, made), 12000, 2 + s % 2 + 8 * s, None))
            if piece: todo.append((r['graph'], to, (words, made), 6000, s, piece))
print(len(todo), 'builds', flush=True)


def one(job):
    name, to, graph, steps, seed, piece = job; path = os.path.join(out, f'{name}_{to}_{seed}_{"on" if piece else "new"}')
    # A name of its own, as the builder reads and writes by the end of the name.
    if piece: shutil.copy(piece, path + '_old.txt')
    loads = graphs.build(exe, graph, steps, seed, path, builders=1, old=path + '_old.txt' if piece else None)
    return dict(name='last pull', moves=4, cycle=12, size=len(graph[0]), seed=seed, steps=steps, loads=loads, graph=name, pull=to, blocks=bool(piece), text=graphs.text(graph))


found = []
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(os.path.join(out, 'log.jsonl'), 'a') as f:
    for row in pool.map(one, todo):
        f.write(json.dumps(row) + '\n'); f.flush()
        if row['loads']: found.append(row)
found.sort(key=lambda r: next_step.level(r['loads']))
print(len(found), 'came out')
for r in found[:12]: print(f"{next_step.level(r['loads']):.2f} {r['graph']} pull by {r['pull']} {'blocks' if r['blocks'] else 'nothing'} seed {r['seed']}:", *sorted(r['loads'], reverse=True))
