"""Two ladders whose back segments also pull each other: backs_help.py EXE OUT STEPS SEEDS JOBS LENGTHS. The graphs of the two fronts (1 or 2 pushes per back segment) with ladders of LENGTHS (5,8,11) segments. Each back is pulled at its four moments by segment 1 and 2 of its own ladder, segment 1 of the other, and for the fourth either segment 3 of the other ladder or the other back segment. Lines go to OUT/log.jsonl."""
import concurrent.futures, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, *4 * ['..'], 'tools'))
import graphs, next_step
if __name__ == "__main__": exe, out, steps, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:6]); os.makedirs(out, exist_ok=True)
turned = lambda word, by: word[by % len(word):] + word[:by % len(word)]


def flyer(core, long, fourth):
    """fourth: (0 own or 1 other ladder, depth)."""
    words, arrows = graphs.parse(open(core).read()); two = 1 + max(v for v, _, _ in arrows); unit = two // 2
    to = lambda s: s // unit * long + s % unit
    made = {(to(v), k, to(s)): n for (v, k, s), n in arrows.items() if s < two and not (v % unit == 0 and k == 'pull')}
    for b in (0, 1):
        for i in range(unit, long): made[b * long + i, 'push', b * long + i - 1] = 4
        for i in range(unit - 1, long - 1): made[b * long + i, 'push', b * long + i - 1] = 3; made[b * long + i, 'pull', b * long + i + 1] = 1
        for c, i in ((0, 1), (0, 2), (1, 1), fourth): made[b * long, 'pull', (b + c) % 2 * long + i] = 1
    return [turned(words[b * unit], 4 * i) for b in (0, 1) for i in range(long)], made


if __name__ == '__main__':
    space, todo = graphs.Space(exe, 4, 12), []
    cores = {1: f'{HERE}/fronts/one_push_pl13.t', 2: f'{HERE}/../../../extension_bank/n4/n4_40/graph.t'}
    for long in map(int, sys.argv[6].split(',')):
        for pushes, core in cores.items():
            for fourth in ((1, 3), (1, 0)):
                g = flyer(core, long, fourth)
                if not space.inner(g): print('impossible:', pushes, long, fourth, flush=True); continue
                todo += [(pushes, long, fourth, g, s) for s in [2, 3, 10, 5, 11, 7, 18, 19][:seeds]]
    print(len(todo), 'builds', flush=True)
    def one(job):
        pushes, long, fourth, g, seed = job
        loads = graphs.build(exe, g, steps, seed, f'{out}/{pushes}_{long}_{fourth[1]}_{seed}', builders=1)
        return dict(name='backs help', moves=4, cycle=12, size=2 * long, seed=seed, steps=steps, loads=loads, pushes=pushes, long=long, fourth=fourth, text=graphs.text(g))
    best = {}
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as f:
        for r in pool.map(one, todo):
            f.write(json.dumps(r) + '\n'); f.flush(); key = r['pushes'], r['long'], r['fourth']
            best.setdefault(key, []).append((next_step.level(r['loads']) if r['loads'] else 99, r['loads']))
    for (pushes, long, fourth), all in sorted(best.items()):
        y, loads = min(all, key=lambda a: a[0]); print(f"{pushes} pushes, {long} per ladder, fourth pull by {'the other back' if fourth[1] == 0 else 'segment 3'}: {y:.2f}", [round(a, 2) for a, _ in all], loads)
