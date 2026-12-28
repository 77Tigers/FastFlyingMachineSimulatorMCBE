"""What the score would choose at some moments of a search that was done: replay.py EXE LOG [--at 0.25 0.5 0.9] [--minutes 50] [--tries 40]
It is given the first part of the builds of the log, and asked for the next step many times (every time another guess). Builds nothing."""
import argparse, collections, os, sys, tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import breed, graphs, next_step


def main():
    arg = argparse.ArgumentParser(); arg.add_argument('exe'); arg.add_argument('log'); arg.add_argument('--at', type=float, nargs='+', default=(.25, .5, .9)); arg.add_argument('--minutes', type=float, default=50); arg.add_argument('--tries', type=int, default=40); o = arg.parse_args()
    rows = graphs.rows_of(o.log)
    search = breed.Search(graphs.Space(os.path.abspath(o.exe), rows[0]['moves'], rows[0]['cycle']), tempfile.mkdtemp(), 1)
    done, promised = 0, {}  # by kind and steps: how many, PL that they were expected to gain at once, PL that they did
    for at in o.at:
        while done < at * len(rows):
            row = dict(rows[done]); known, parent = search.known.get(row['graph']), search.known.get(row.get('parent'))
            belief = known.belief if known else parent.belief.child() if parent else search.fresh(row['size'])
            if done > 20 and row['steps']:
                L = search.learned; kind = row['name'] if row['name'] != 'start' else 'start'
                n, said, came = promised.get((kind, row['steps'] // 1000), (0, 0, 0))
                y = next_step.level(row['loads']) if row['loads'] else 99
                promised[kind, row['steps'] // 1000] = n + 1, said + float(next_step.gain(search.best, belief.middle + L.lighter(row['steps'], row['size']), *L.sides(row['steps'], belief.variance))), came + max(0, search.best - y)
            search.put(row); done += 1
        search.next = 0; search.rows.pop() and search.put(dict(rows[done - 1]))  # learn now
        left = 60 * o.minutes * (1 - at)
        kinds, whom = collections.Counter(), collections.Counter()
        for _ in range(o.tries):
            score, kind, steps, what = search.choose(left); kinds[kind, steps // 1000] += 1
            if kind != 'design': whom[id(what)] += 1
        L = search.learned
        print(f'after {done} builds, best {search.best:.2f}, {left / 60:.0f} min left: curve {L.curve[0]:.2f} {L.curve[1]:.3f} +- {L.unsure:.2f}, luck {L.luck:.2f} x{L.wrong:.1f}, own {L.own:.2f}, child {L.child[0]:.2f} {L.child[1]:.2f} +- {L.child_unsure:.2f}, seconds {L.seconds[0]:.1f} {L.seconds[1]:.1f}, think {L.think:.1f}')
        print('  chosen:', ', '.join(f'{n}x {k} {s}k' for (k, s), n in kinds.most_common()), '| graphs:', len(whom), 'the most often', max(whom.values(), default=0))

    print('gained at once:', ', '.join(f'{n}x {k} {s}k said {a:.2f} came {b:.2f}' for (k, s), (n, a, b) in sorted(promised.items())))


if __name__ == '__main__': main()
