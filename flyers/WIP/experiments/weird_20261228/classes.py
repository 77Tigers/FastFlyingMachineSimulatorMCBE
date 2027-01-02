"""Which start times does a flyer have, and where does it get the other half from? classes.py [SPEED] [HEAVIEST] [WAY OUT.jsonl: the lightest graphs of one way, as a start for a search]
A push of all moves makes the next segment start 4 ticks earlier. At N2 and N4 (cycles of 8 and 12) a chain of such pushes only ever has every second start time, at N3 and N5 it has all. But a root wants a puller for each of them. So an even flyer
needs a bridge: a segment that is in time with neither half, or a second root. Counts the ways in the lightest flyers per graph: pushes, how many moves, from which kind of word to which, and by how much the start changes."""
import collections, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'flyers/data')); sys.path.append(os.path.join(ROOT, 'tools')); import next_step
from builds import Builds
def beat(c): return 1 + (c % 2 == 0)    # in an odd cycle every segment gets to odd ticks
kind = lambda w: min(w[i:] + w[:i] for i in range(0, len(w), beat(len(w))))[::beat(len(w))]
def plain(w): c = len(w); m = w.count('1'); return next((s for s in range(0, c, beat(c)) if all(w[(s + 2 * i) % c] == '1' for i in range(m))), None)
def way(words, arrows):
    """(roots, halves of the start times, the odd segments as MOVES THEY ARE PUSHED+PUSHES THEY GIVE) of a graph with arrows {(victim, kind, source): moves}."""
    pushed = {v for (v, k, _) in arrows if k == 'push'}; starts = [plain(w) for w in words]; count = lambda i, end: sum(n for key, n in arrows.items() if key[end] == i and key[1] == 'push')
    return len(words) - len(pushed), len({s % 4 if len(words[0]) % 2 == 0 else 0 for s in starts if s is not None}), ' '.join(sorted(f'{count(i, 0)}+{count(i, 2)}' for i, s in enumerate(starts) if s is None)) or '-'
if __name__ == '__main__':
    from builds import Builds
    speed, top = float(sys.argv[1]) if len(sys.argv) > 1 else 3.33, float(sys.argv[2]) if len(sys.argv) > 2 else 14.5; best = {}; found = collections.defaultdict(list)
    for (words, arrows), loads, how in Builds().rows(speed=speed):
        if loads and (level := next_step.level(loads)) <= top and level < best.get(key := (tuple(words), tuple(sorted(arrows.items()))), (99,))[0]: best[key] = level, loads
    for (words, arrows), (level, loads) in best.items(): found[way(words, dict(arrows))].append((level, len(words), words, dict(arrows), loads))
    if len(sys.argv) > 3:
        import json, graphs
        with open(sys.argv[4], 'w') as log:
            for level, n, words, arrows, loads in sorted(found[eval(sys.argv[3])], key=lambda x: x[:2])[:12]: log.write(json.dumps(dict(name='start', moves=words[0].count('1'), cycle=len(words[0]), size=n, steps=12000, loads=list(loads), text=graphs.text((list(words), arrows)))) + '\n')
    else:
        print(len(best), 'graphs up to', top); print('roots, halves of the start times, odd segments as MOVES THEY ARE PUSHED+PUSHES THEY GIVE: graphs, lightest level and size')
        for k, all_ in sorted(found.items(), key=lambda x: min(x[1], key=lambda y: y[:2])[:2])[:40]: print(*k, ':', len(all_), '%.2f %d' % min(x[:2] for x in all_))
