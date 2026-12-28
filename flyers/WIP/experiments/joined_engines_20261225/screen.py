"""Graphs of any timing: reads them from flyers, puts them in order by the estimate, builds the best of every family in turns. For all speeds, and there is no push limit to aim for.
A graph is (words, {(victim, kind, source): moves}): a word has a 1 for every tick at which its segment starts a move. `run(exe, out, minutes, graphs)`, with graphs = {'FAMILY: NAME': graph}. OUT/log.jsonl keeps all builds and goes on where it stopped,
OUT/flyers the KEEP best flyers of every run."""
import collections, json, os, re, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
from graphs import build, estimate as said, loads_of, read, rows_of, text, whole  # shared by all searches
from next_step import level as worth  # until 2026-12-26 02:10 this was another formula, which was against big flyers; numbers in older logs and notes are from that one
KEEP = 30
def estimate(exe, g): l = loads_of(exe, g); return worth(l) if l else 999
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
