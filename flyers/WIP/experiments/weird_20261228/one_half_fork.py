"""one_half.py with two chains in front of the root, so that segments 1, 2 and 3 can share their jobs: one_half_fork.py EXE OUT MINUTES JOBS [--long 5,6] [--at 0,1,2]
The chain forks after segment --at (0: the root pushes two). Q is pushed by segment 3 of the first chain. Who gives the moves that are left: anybody of the first four of both chains, all ways; those with the least burden are built."""
import itertools, random, helix, classes; from helix import graphs
def forks(S, long, at):
    N = {w[::2]: i for i, w in enumerate(S.words)}; push, pull = S.by['push'], S.by['pull']; row = [N['010111']] + [N[w] for w in (['111100', '110011', '001111'] * 9)[:long]]
    nodes = [(w, i - 1) for i, w in enumerate(row)] + [(row[i], at if i == at + 1 else long + i - at - 1) for i in range(at + 1, long + 1)]; q = len(nodes); nodes.append((N['111010'], 3)); depth = {i: i for i in range(long + 1)} | {long + i - at: i for i in range(at + 1, long + 1)} | {q: 4}; made = {}
    for v, (w, p) in enumerate(nodes):
        if v: made.update({(v, t): ('push', p) for t in push[nodes[p][0], w]})
    for v, (w, _) in enumerate(nodes):
        kids = [k for k, (_, p) in enumerate(nodes) if v and p == v and k != q]; back = [(t, k) for k in kids for t in pull[nodes[k][0], w]]
        if back: t, k = min(back); made[v, t] = 'pull', k
    todo = [(v, t) for v, (w, _) in enumerate(nodes) for t in S.moves(w) if (v, t) not in made]
    ways = [[(how, s) for how in ('pull', 'push') for s in range(1, len(nodes)) if s != v and (depth[v] <= depth[s] <= depth[v] + 4 if how == 'pull' else v == q and depth[s] <= 4) and t in S.by[how][nodes[s][0], nodes[v][0]]] for v, t in todo]
    for who in itertools.product(*ways): yield f'fork at {at}, {long} long: ' + ' '.join(f'{v}.{t}:{how}{s}' for (v, t), (how, s) in zip(todo, who)), ([w for w, _ in nodes], {**made, **dict(zip(todo, who))})
if __name__ == '__main__':
    arg, add = helix.options(__doc__); add('--long', type=helix.many, default=[5, 6]); add('--at', type=helix.many, default=[0, 1, 2]); add('--top', type=int, default=60)
    a = arg.parse_args(); a.exe = helix.os.path.abspath(a.exe); S = graphs.Space(a.exe, 4, 12); rng = random.Random(a.seed); all_ = []
    for l in a.long:
        for at in a.at: some = [(n, S.graph(x)) for n, x in forks(S, l, at)]; print('fork at', at, 'long', l, len(some), flush=True); all_ += rng.sample(some, min(300, len(some)))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(a.jobs) as pool: b = list(pool.map(lambda x: (graphs.estimate(a.exe, x[1]) or {}).get('burden', 99), all_))
    order = sorted(range(len(all_)), key=lambda i: b[i])[:a.top]; helix.run(a, 'one half fork', [all_[i] for i in order])
