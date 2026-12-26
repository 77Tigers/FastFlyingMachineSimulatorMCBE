"""Designs by hand: one ladder and leaves, for any speed (NOTES.md, 14:45). leaves.py EXE STEPS SEEDS JOBS OUT.jsonl MINUTES MOVES:LENGTH[,LENGTH]:TOP..   LENGTH 14+6: every set of leaves also with a ladder of 6 in front of one of the leaves, which then is pulled back by it
The root is only pulled. The ladder in front of it covers some of its moves (every 2nd segment back), each other move is pulled by a *leaf*: a segment that moves nobody else, pushed by the root and by one or two of the first of the ladder. The best graph at 3 bps is just that, with one leaf. Tries all sets of leaves with the fewest partners; the lightest by the
estimate are built (TOP per length), and the best known graph with as many steps."""
import itertools, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, *4 * ['..'], 'tools')); import graphs, next_step
BEST = {3: 'seven_blocks_from_9_3bps', 4: 'PL14_333', 5: 'one_block_from_18_357'}
def leaves(s, ladder, k, near):
    """[(partners besides the root, word, {tick: (kind, source)})] of the leaves that can pull the root's tick k, moved by the first `near` of the ladder."""
    found = []
    for w in range(len(s.words)):
        if k not in s.by['pull'][w, ladder[0]]: continue
        ticks = s.moves(w); can = {x: {t: kind for kind in ('pull', 'push') for t in s.by[kind][ladder[x], w]} for x in range(near)}
        for n in (0, 1, 2):
            for others in itertools.combinations(range(1, near), n):
                made = {t: (can[x][t], x) for x in (*reversed(others), 0) for t in ticks if t in can[x]}
                if len(made) == len(ticks) and {x for _, x in made.values()} >= set(others): found.append((n, w, made))
    least = min((f[0] for f in found), default=0); return [f for f in found if f[0] <= least + 1]
def carry(s, words, made, v, n):
    """The graph with a ladder of n in front of segment v, which is pulled back by its first two in place of others; None if v cannot push one."""
    words, made = list(words), dict(made); push, pull = s.by['push'], s.by['pull']; last = lambda w, x: pull[x, w]
    follow = {w: max(s.plain, key=lambda x: len(push[w, x])) for w in {words[v], *s.plain}}; first = follow[words[v]]; second = follow[first]; lost = set(s.moves(first)) - push[words[v], first]
    if not lost <= pull[second, first]: return None
    a = len(words); words += [first]; [words.append(follow[words[-1]]) for _ in range(n - 1)]
    for i in range(a, len(words)):
        by = v if i == a else i - 1; back = pull[words[i + 1], words[i]] if i + 1 < len(words) else set()
        for t in s.moves(words[i]): made[i, t] = ('pull', i + 1) if t in back else ('push', by)
    helped = 0
    for x in (a, a + 1):  # instead of the one who does least for v
        for t in pull[words[x], words[v]]:
            does = [s_ for (u, _), (_, s_) in made.items() if u == v]
            if made[v, t][1] not in (a, a + 1) and made[v, t][1] == min(set(does) - {a, a + 1}, key=does.count): made[v, t] = ('pull', x); helped += 1
    return (words, made) if helped else None
def designs(s, length, near=5, front=0):
    h = s.cycle; row = lambda i: s.number[''.join('1' if (t + 4 * i) % h in range(0, 2 * s.m, 2) else '0' for t in range(h))]; ladder = [row(i) for i in range(length)]; found = {}
    covers = {}  # tick of the root: the first of the ladder that can pull it
    for i in range(1, near):
        for t in s.by['pull'][ladder[i], ladder[0]]: covers.setdefault(t, i)
    for own in itertools.product((0, 1), repeat=len(covers)):  # a move that the ladder could make may also be for a leaf
        mine = {t: i for (t, i), yes in zip(covers.items(), own) if yes}; rest = [t for t in s.moves(ladder[0]) if t not in mine]
        if len(rest) > s.m - len(covers) + 1: continue
        for some in itertools.product(*(leaves(s, ladder, t, near) for t in rest)):
            made = {(0, t): ('pull', i) for t, i in mine.items()}; words = list(ladder)
            for i in range(1, length):
                last = s.by['pull'][ladder[i + 1], ladder[i]] if i + 1 < length else set()
                for t in s.moves(ladder[i]): made[i, t] = ('pull', i + 1) if t in last else ('push', i - 1)
            for t, (_, w, how) in zip(rest, some): made[0, t] = ('pull', len(words)); made.update({(len(words), u): x for u, x in how.items()}); words.append(w)
            name = f'{len(ladder)}: ' + ', '.join(f'{t // 2} by {i}' for t, i in mine.items()) + '; ' + ', '.join(f'{t // 2} by {s.words[w][::2]} of {"+".join(str(x) for x in sorted({x for _, x in how.values()}))}' for t, (_, w, how) in zip(rest, some))
            if not front: found[name] = s.graph((words, made))
            for v in range(length, len(words)) if front else ():
                g = carry(s, words, made, v, front)
                if g: found[f'{name}; {front} in front of {s.words[words[v]][::2]}'] = s.graph(g)
    return found
def main():
    exe = os.path.abspath(sys.argv[1]); steps, seeds, jobs = map(int, sys.argv[2:5]); out = sys.argv[5]; end = time.time() + 60 * float(sys.argv[6]); os.makedirs(out + '_flyers', exist_ok=True); todo, lock, got = {}, threading.Lock(), {}
    for a in sys.argv[7:]:
        m, lengths, top = a.split(':'); m = int(m); s = graphs.Space(exe, m, 2 * m + 4); todo[f'N{m} best known'] = graphs.read(exe, os.path.join(here, 'best', BEST[m] + '.flyer'))
        for l in lengths.split(','):
            long, _, front = l.partition('+'); d = designs(s, int(long), front=int(front or 0))
            with ThreadPoolExecutor(jobs) as pool: said = {n: next_step.level(x) for n, x in zip(d, pool.map(lambda g: graphs.loads_of(exe, g) if time.time() < end - 30 * float(sys.argv[6]) else None, d.values())) if x}
            print(f'N{m}, ladder of {l}: {len(d)} designs, {len(said)} estimated', *(f'{x:.1f}' for x in sorted(said.values())[:8]), flush=True)
            for n in sorted(said, key=said.get)[:int(top)]: todo[f'N{m} ladder of {n}'] = d[n]
    def one(job):
        seed, name = job; g = todo[name]
        if time.time() > end: return
        path = os.path.join(out + '_flyers', f'{abs(hash(name))}_{steps}_{seed}'); l = graphs.build(exe, g, steps, seed, path)
        with lock: got.setdefault(name, []).append(l); open(out, 'a').write(json.dumps(dict(name=name, moves=g[0][0].count('1'), cycle=len(g[0][0]), steps=steps, seed=seed, loads=l, text=graphs.text(g), flyer=os.path.basename(path) + '.flyer')) + '\n')
    with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, [(s, n) for s in range(1, seeds + 1) for n in todo]))
    for name in sorted(got, key=lambda n: (n[:2], min((next_step.level(x) for x in got[n] if x), default=99))):
        l = sorted((x for x in got[name] if x), key=next_step.level); print(f'{name}, {len(todo[name][0])} segments:', *(f'{next_step.level(x):.2f}' for x in l), '| loads', *(l[0] if l else ['nothing']))
if __name__ == '__main__': main()
