"""The smallest light back: small.py EXE OUT MINUTES JOBS [--speed 4/12] [--strands 2,3,4,6] [--core 2] [--far 5] [--most 5] [--steps 4000] [--again 12] [--limit N].
The tiling with 2 pushes and 2 pulls is a bundle of ladders: every segment is pushed by the one behind it, pulled by the one in front, and pulled once more by a ladder beside it. So a back of it is a bundle that begins somewhere. Here: STRANDS equal ladders, each some ticks after the
one before, closed around. Of each the first CORE segments move by themselves (the first one is only pulled), what pulls them from further ahead (up to segment FAR) is moved from outside. All ways to share out the moves are built, those with the fewest partners first; nobody
pulls more than MOST - 3 times beside its pushes. Only the loads of the core count, so this says how light a back can be, not a flyer. Every build is a line in OUT/log.jsonl."""
import argparse, collections, itertools, json, os, random, sys, time; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step, subprocess
def backs(space, k, d, core, far, most):
    n, c = space.m, space.cycle; first = '10' * n + '0' * (c - 2 * n); later = lambda by: first[-(by % c):] + first[:-(by % c)] if by % c else first; number = lambda b, i: space.number[later(b * d - 4 * i)]
    ways = []
    for i in range(core):
        v = number(0, i); slots = []
        for t in space.moves(v):
            who = [('pull', b, j) for b in range(k) for j in range(far + 1) if (b, j) != (0, i) and t in space.by['pull'][number(b, j), v]]
            if i and t in space.by['push'][number(0, i - 1), v]: who.append(('push', 0, i - 1))
            slots.append(who)
        ways.append([w for w in itertools.product(*slots) if len({x for x in w if x[0] == 'pull'}) == sum(x[0] == 'pull' for x in w) and (not i or w.count(('push', 0, i - 1)) >= 1)])
    for pick in itertools.product(*ways):
        gives = collections.Counter(); partners = collections.defaultdict(set)
        for i, w in enumerate(pick):
            for kind, b, j in w: gives[j] += 1; partners[i].add((b, j)); partners[j].add((-b % k, i))
        if any(g + (3 if j >= core - 1 else 0) > most for j, g in gives.items()): continue
        used = sorted({(b + s) % k * 100 + j for s in range(k) for w in pick for _, b, j in w} | {s * 100 + i for s in range(k) for i in range(core)}); at = {(u // 100, u % 100): a for a, u in enumerate(used)}
        arrows = collections.Counter((at[s, i], kind, at[(s + b) % k, j]) for s in range(k) for i, w in enumerate(pick) for kind, b, j in w)
        yield (sum(len(p) for p in partners.values()) / 1000 + sum(len(partners[i]) for i in range(core)), max(partners), str(pick)), f"{k} strands {d} later: " + '; '.join(f"{i} by " + ' '.join(f"{'>' if kind == 'push' else '<'}{b}.{j}" for kind, b, j in w) for i, w in enumerate(pick)), ([space.words[number(*divmod(u, 100))] for u in used], dict(arrows)), [at[s, i] for s in range(k) for i in range(core)]
def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument; add('exe'); add('out'); add('minutes', type=float); add('jobs', type=int); add('--speed', default='4/12'); add('--strands', default='2,3,4,6'); add('--core', type=int, default=2); add('--far', type=int, default=5); add('--most', type=int, default=5); add('--steps', type=int, default=4000); add('--again', type=int, default=12); add('--limit', type=int, default=10 ** 9); add('--seed', type=int, default=1); a = arg.parse_args(); m, c = map(int, a.speed.split('/'))
    space = graphs.Space(os.path.abspath(a.exe), m, c); end = time.time() + 60 * a.minutes; os.makedirs(a.out, exist_ok=True); log = open(a.out + '/log.jsonl', 'a'); rng = random.Random(a.seed); all_ = []
    for k in map(int, a.strands.split(',')):
        some = [x for d in range(2 if k > 1 else 0, c if k > 1 else 1, 2) if k * d % c == 0 for x in backs(space, k, d, a.core, a.far, a.most)]; some.sort(key=lambda x: x[0]); print(k, 'strands:', len(some), 'backs', flush=True); all_.append(some[:a.limit])
    all_ = [x for row in itertools.zip_longest(*all_) for x in row if x]; best = {}
    def one(i, steps):
        if time.time() > end: return
        _, name, g, core = all_[i]; seed = rng.randrange(10 ** 6); t = time.time(); path = f'{a.out}/{i}_{seed}'; open(path + '.t', 'w').write(graphs.text(g) + ''.join(f'given {j}\n' for j in range(len(g[0])) if j not in core))
        try: said = subprocess.run([space.exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(seed), '--builders', '1'], capture_output=True, text=True, timeout=max(1, min(120, end - t))).stdout
        except subprocess.TimeoutExpired: return
        finally: os.remove(path + '.t')
        loads = graphs.loads_in(said); wrong = [l for l in said.splitlines() if l.startswith('   ') and 'is hit 0' not in l]
        if not loads or wrong: return
        own = [loads[j] for j in core]; level = next_step.level(own); log.write(json.dumps(dict(back=name, moves=m, cycle=c, core=own, outside=[l for j, l in enumerate(loads) if j not in core], level=level, steps=steps, seed=seed, seconds=round(time.time() - t, 1), text=graphs.text(g))) + '\n'); log.flush()
        if level < best.get(i, (99,))[0]: best[i] = level, own, steps
    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(lambda i: one(i, a.steps), range(len(all_)))); steps = a.steps; print(len(best), 'built', flush=True)
        while a.again and best and time.time() < end: steps *= 3; list(pool.map(lambda i: one(i, steps), [i for i in sorted(best, key=best.get)[:a.again] for _ in range(3)]))
    for i in sorted(best, key=best.get)[:14]: print(f'{best[i][0]:.2f}', all_[i][1], best[i][1], best[i][2], 'steps')
if __name__ == '__main__': main()
