"""Graphs of any timing: reads them from flyers, puts them in order by the estimate, builds the best of every family in turns. For all speeds, and there is no push limit to aim for.
A graph is (words, {(victim, kind, source): moves}): a word has a 1 for every tick at which its segment starts a move. `run(exe, out, minutes, graphs)`, with graphs = {'FAMILY: NAME': graph}. OUT/log.jsonl keeps all builds and goes on where it stopped,
OUT/flyers the KEEP best flyers of every run."""
import collections, json, os, re, statistics as st, subprocess, threading, time
from concurrent.futures import ThreadPoolExecutor
KEEP = 30
def worth(loads):
    """A PL with a fraction, for searches that need one number: at that limit just one block would be too many. PL15 is always from 14 to 15, whatever the size of the flyer, and segments below the next limit do not count: 15 in two segments is 14.5, in five 14.8. Never the mean of the segments: see CLAUDE.md.
    Until 2026-12-26 02:10 this was another formula, which was against big flyers; numbers in older logs and notes are from that one."""
    over = 0
    for n, l in enumerate(sorted(loads, reverse=True), 1):
        over += l; at = (over - 1) / n  # the first n are above it, if the next one is not
        if n == len(loads) or sorted(loads, reverse=True)[n] <= at: return at
def read(exe, flyer):
    lines = subprocess.run([exe, 'timing', flyer], capture_output=True, text=True, check=True).stdout.splitlines()
    return [l.split()[1] for l in lines if l.startswith('word')], {(int(p[1]), p[2], int(p[3])): int(p[4]) for p in map(str.split, lines) if p[0] == 'arrow'}
def text(g): return ''.join(f'word {w}\n' for w in g[0]) + ''.join(f'arrow {v} {k} {s} {m}\n' for (v, k, s), m in sorted(g[1].items()))
def later(word, ticks): ticks %= len(word); return word[-ticks:] + word[:-ticks] if ticks else word
def join(*parts):
    """Several flyers in one graph, one after the other: (graph, ticks later)."""
    words, arrows = [], {}
    for (w, a), ticks in parts:
        arrows.update({(v + len(words), k, s + len(words)): m for (v, k, s), m in a.items()}); words += [later(x, ticks) for x in w]
    return words, arrows
def give(g, victim, kind, old, new, moves):
    """From now on `new` makes so many of the moves that `old` made: possible in any timing if the two move at the same ticks."""
    words, a = g; assert words[old] == words[new] and new != victim; a[victim, kind, old] -= moves; a[victim, kind, new] = a.get((victim, kind, new), 0) + moves
    if not a[victim, kind, old]: del a[victim, kind, old]
def whole(g):
    near, seen, walk = collections.defaultdict(set), {0}, [0]
    for v, _, s in g[1]: near[v].add(s); near[s].add(v)
    while walk:
        for b in near[walk.pop()] - seen: seen.add(b); walk.append(b)
    return len(seen) == len(g[0])
open_ones = threading.local()  # one program per thread that stays open: what it worked out about the words of one graph helps with the next
def loads_of(exe, g):
    """What every segment should weigh by the estimate, with the timing of the graph. None if it cannot tell."""
    if not hasattr(open_ones, 'p') or open_ones.p.poll() is not None: open_ones.p = subprocess.Popen([exe, 'estimate', '--many'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    lines = text(g).splitlines(); words = g[0]; p = open_ones.p
    p.stdin.write('\n'.join([f"graph {len(words)} {words[0].count('1')} {len(words[0])}", *(l for l in lines if l[0] == 'a'), 'steps 100', 'prefer ' + ' '.join(words), 'end']) + '\n'); p.stdin.flush(); got = open_ones.last = json.loads(p.stdout.readline() or 'null'); return got and got['loads']
def estimate(exe, g): l = loads_of(exe, g); return worth(l) if l else 999
def build(exe, g, steps, seed, path):
    """`steps`: per segment, as `graph-construct` counts them for a flyer of 10."""
    open(path + '.t', 'w').write(text(g)); said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps * len(g[0]) // 10), '--seed', str(seed), '-o', path + '.flyer'], capture_output=True, text=True).stdout
    os.remove(path + '.t'); m = re.search(r'loads \[(.*?)\]', said); return [int(x) for x in m[1].split(',')] if m and '(0 problems)' in said else None
def rows_of(log):
    """The lines of a log; one that was cut off, as somebody still writes or was stopped, is left out."""
    rows = []
    for l in open(log) if os.path.exists(log) else ():
        try: rows.append(json.loads(l))
        except json.JSONDecodeError: pass
    return rows
def run(exe, out, minutes, graphs, steps=110000, seeds=2):
    exe = os.path.abspath(exe); os.makedirs(out + '/flyers', exist_ok=True); log, end = os.path.join(out, 'log.jsonl'), time.time() + 60 * minutes; path = os.path.join(out, 'estimates.json')
    known = json.load(open(path)) if os.path.exists(path) else {}; new = [g for g in graphs if g not in known]; print(len(graphs), 'graphs,', len(new), 'to estimate', flush=True)
    with ThreadPoolExecutor(5) as pool:  # at most a third of the time
        for name, e in zip(new, pool.map(lambda g: estimate(exe, graphs[g]) if time.time() < end - 40 * minutes else None, new)):
            if e: known[name] = e
    json.dump(known, open(path, 'w')); rows = rows_of(log); done = {(r['name'], r['seed']) for r in rows}; queue = collections.defaultdict(list)
    for g in sorted((g for g in graphs if g in known and (g, seeds) not in done), key=known.get): queue[g.split(':')[0]].append(g)
    print(len(known), 'estimated', flush=True)
    while time.time() < end and any(queue.values()):
        for family in [f for f in queue if queue[f]]:
            if time.time() > end: break
            name = queue[family].pop(0)
            for s in range(1, seeds + 1):
                f = os.path.join(out, 'flyers', re.sub(r'\W+', '_', name) + f'_{s}'); rows.append(dict(name=name, seed=s, loads=build(exe, graphs[name], steps, s, f), file=f + '.flyer')); open(log, 'a').write(json.dumps(rows[-1]) + '\n')
            kept = sorted((r for r in rows if r['loads'] and os.path.exists(r['file'])), key=lambda r: worth(r['loads'])); [os.remove(r['file']) for r in kept[KEEP:]]
    show(rows, known)
def show(rows, known={}):
    G, F = collections.defaultdict(list), collections.defaultdict(list)
    for r in rows:
        if r['loads']: G[r['name']].append(r['loads']); F[r['name'].split(':')[0]].append(worth(r['loads']))
    print(len(G), 'graphs built. What the flyers are worth, per family:')
    for f, L in sorted(F.items(), key=lambda x: st.median(x[1])): print(f'  {f:80} {len(L):3} builds: middle {st.median(L):.2f}, best {min(L):.2f}')
    for g, L in sorted(G.items(), key=lambda x: st.mean(map(worth, x[1])))[:14]: b = min(L, key=worth); print(f'{g}: {[round(worth(l), 2) for l in L]} | PL {max(b)} {sorted(b, reverse=True)}, estimate {known.get(g, 0):.2f}')
