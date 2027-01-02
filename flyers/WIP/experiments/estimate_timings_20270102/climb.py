"""Makes a graph lighter on paper, from one that was built: climb.py EXE OUT SECONDS START.. (flyers or logs, of which the best few). Writes the lowest `expected` per start, and the graphs, to OUT.jsonl.
It takes changed copies and keeps the best ones, a few lines side by side so that it does not stop at the first hollow."""
import json, os, random, sys, time
sys.path.append('../../../../tools')
import graphs, next_step

WIDE = 12  # so many graphs are kept to go on from


def main():
    exe, out, seconds, starts = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4:]
    known = []
    for path in starts:
        if path.endswith('.jsonl'):
            best = {}
            for r in graphs.rows_of(path):
                if r.get('loads') and r.get('text'):
                    y = next_step.level(r['loads'])
                    if y < best.get(r['text'], 99):
                        best[r['text']] = y
            known += [(y, graphs.parse(text), path) for text, y in sorted(best.items(), key=lambda one: one[1])[:3]]
        else:
            graph, loads = graphs.look(exe, path)
            known.append((next_step.level(loads), graph, path))
    for number, (built, graph, path) in enumerate(known):
        space = graphs.Space(exe, graph[0][0].count('1'), len(graph[0][0]), False, ())
        rng, said, inner = random.Random(number), graphs.estimate(exe, graph), space.inner(graph)
        if not inner or not said:
            print('no inner form', path)
            continue
        begin, pool, seen = said['expected'], [(said['expected'], 0, inner, said['loads'])], set()
        end, tried = time.time() + seconds, 0
        while time.time() < end:
            one = pool[min(int(rng.expovariate(0.5)), len(pool) - 1)]
            new = space.child(one[2], rng, [round(load) for load in one[3]])
            if not new:
                continue
            graph = space.graph(new)
            key = graphs.text(graph)
            if key in seen or not graphs.whole(graph):
                continue
            seen.add(key)
            said = graphs.estimate(exe, graph)
            tried += 1
            if said and 'text' in said['timing']:
                pool = sorted([*pool, (said['expected'], tried, new, said['loads'])], key=lambda one: one[:2])[:WIDE]
        print(f'built {built:.2f} expected {begin:.2f} -> {pool[0][0]:.2f} with {len(pool[0][2][0])} segments, {tried} tried:', os.path.basename(path), flush=True)
        with open(out + '.jsonl', 'a') as f:
            for expected, _, inner, loads in pool:
                graph = space.graph(inner)
                f.write(json.dumps(dict(expected=expected, size=len(graph[0]), start=path, built=built, text=graphs.text(graph))) + '\n')


if __name__ == '__main__':
    main()
