"""How good is the estimate of the graph constructor, at any sort of timing?

    python tools/judge_estimate.py build EXE OUT SECONDS JOBS TIMING..    builds random graphs (4 to 12 segments) for real, a graph per timing in turn, all with the same effort, whatever the estimate says of them: OUT/log.jsonl. TIMING: NAME=MOVES/CYCLE[:RHYTHM,RHYTHM]
    python tools/judge_estimate.py build EXE OUT SECONDS JOBS --again LOG    the graphs of a log once more with other seeds: how much of a level is luck?
    python tools/judge_estimate.py judge LOG.. --exe EXE..    how good is each of these estimates on those graphs? `-`: what the log says itself. --held: only the timings with a name that starts with an H, which nobody fits anything to

Per timing: `order` is the rank correlation of `expected` and the level of the flyer, `shift` what the PL is above it, `spread` how much that differs, and then what it is for: take the best of 8 random graphs by the estimate, how much lighter is that one than any, and what part of the best that is possible.
Long runs go through `python tools/boxed.py`. The numbers in `Estimate::expected` come from flyers/WIP/experiments/estimate_timings_20270102."""
import collections, functools, json, os, random, statistics as st, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import graphs, next_step

EFFORT = 1_200_000  # steps of a build, for so many pistons and 40 more: about half a minute


def ranks(values):
    """Equal values share the middle of their places."""
    first = {v: i for i, v in reversed(list(enumerate(sorted(values))))}
    count = collections.Counter(values)
    return [first[v] + (count[v] - 1) / 2 for v in values]


def linked(a, b):
    """Rank correlation."""
    return st.correlation(ranks(a), ranks(b)) if min(a) < max(a) and min(b) < max(b) else 0.0


def part(rows, rng=random.Random(1), draws=3000):
    """Of 8 graphs the one that the estimate likes best: how much lighter is it than any, and what part of the best possible is that? `rows`: (estimate, level)."""
    got = top = any_ = 0
    for _ in range(draws):
        some = rng.sample(rows, 8)
        got, top, any_ = got + min(some)[1], top + min(r[1] for r in some), any_ + st.fmean(r[1] for r in some)
    return (any_ - got) / draws, (any_ - got) / (any_ - top) if any_ > top else 0.0


def expected(said):
    """What an estimate expects. None if it finds no timing: a search leaves those graphs out."""
    return said.get('expected') if said and 'text' in said['timing'] else None


def read(logs, held=False):
    """(row, level) of every graph that was built."""
    for log in logs:
        for row in map(json.loads, open(log)):
            if row['loads'] and row['name'].startswith('H') == held:
                yield row, float(next_step.level(row['loads']))


@functools.cache
def parsed(text):
    return graphs.parse(text)


def ask(exe, texts, threads=6):
    """What this exe says of every graph, the answers in the order of `texts`."""
    with ThreadPoolExecutor(threads) as pool:
        return list(pool.map(lambda text: graphs.estimate(os.path.abspath(exe), parsed(text)), texts))


def table(rows):
    """Prints how good the estimate is per timing, and returns {timing: (order, part)}. `rows`: {timing: [(estimate, level)]}"""
    out = {}
    print('timing        graphs  order  shift spread  gain of best-of-8, part of what is possible')
    for name, own in sorted(rows.items()):
        if len(own) < 9:
            continue
        off = [level - said for said, level in own]
        shift = st.median(off)
        gain, share = part(own)
        out[name] = linked(*zip(*own)), share
        print(f'{name:14}{len(own):5}  {out[name][0]:+.2f}  {shift:+5.1f}  {1.48 * st.median(abs(o - shift) for o in off):4.1f}  {gain:5.2f} {100 * share:4.0f}%')
    if out:
        print(f"{'all':14}{sum(map(len, rows.values())):5}  {st.mean(v[0] for v in out.values()):+.2f}                     {100 * st.mean(v[1] for v in out.values()):4.0f}%")
    return out


def judge(logs, exes, held):
    graphs_ = list(read(logs, held))
    for exe in exes:
        says = [row['expected'] for row, _ in graphs_] if exe == '-' else [expected(said) for said in ask(exe, [row['text'] for row, _ in graphs_])]
        rows = collections.defaultdict(list)
        for (row, level), said in zip(graphs_, says):
            if said is not None:
                rows[row['name']].append((said, level))
        print(f'-- {exe}: no timing for {sum(said is None for said in says)} of {len(says)} that were built')
        table(rows)


def space(exe, spec):
    """(name, graphs.Space) of a timing."""
    name, rest = spec.split('=')
    speed, _, rhythms = rest.partition(':')
    return name, graphs.Space(exe, *map(int, speed.split('/')), rhythms=rhythms.split(',') if rhythms else ())


def build(exe, out, seconds, jobs, specs, again=None):
    os.makedirs(out + '/flyers', exist_ok=True)
    end, turn, lock, log = time.time() + seconds, 0, threading.Lock(), open(out + '/log.jsonl', 'a')
    old = [json.loads(line) for line in open(again)] if again else []
    random.Random(5).shuffle(old)
    with ThreadPoolExecutor(4) as pool:
        spaces = list(pool.map(lambda spec: space(exe, spec), specs))

    def design(rng):
        """The next graph: (name, graph), or None if nothing was found."""
        nonlocal turn
        with lock:
            if again:
                return (one := old.pop())['name'], parsed(one['text'])
            name, own = spaces[turn % len(spaces)]
            turn += 1
        for _ in range(300):
            found = own.design(rng.randint(4, 12), rng)
            if found and graphs.whole(graph := own.graph(found[0])):
                return name, graph

    def work(k):
        rng = random.Random(f'{out} {k} {time.time()}')
        while time.time() < end and (old or not again):
            if not (found := design(rng)):
                continue
            name, graph = found
            seed, began = rng.randrange(10 ** 6), time.time()
            steps = EFFORT // (40 + sum(word.count('1') for word in graph[0]))
            try:
                loads = graphs.build(exe, graph, steps, seed, f'{out}/flyers/{seed}', builders=1, seconds=150)
            except Exception:  # too slow
                loads = None
            row = dict(name=name, size=len(graph[0]), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - began, 1), expected=expected(graphs.estimate(exe, graph)), text=graphs.text(graph))
            with lock:
                log.write(json.dumps(row) + '\n')
                log.flush()
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(work, range(jobs)))


if __name__ == '__main__':
    what, rest = (sys.argv[1:2] or [''])[0], sys.argv[2:]
    if what == 'build' and len(rest) > 4:
        again = rest[5] if rest[4] == '--again' else None
        build(os.path.abspath(rest[0]), rest[1], float(rest[2]), int(rest[3]), [] if again else rest[4:], again)
    elif what == 'judge' and '--exe' in rest:
        held = '--held' in rest
        rest = [arg for arg in rest if arg != '--held']
        cut = rest.index('--exe')
        judge(rest[:cut], rest[cut + 1:], held)
    else:
        sys.exit(__doc__)
