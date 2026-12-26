"""Draws who moves whom as a tree of pushes: family_tree.py EXE FLYER|FILE.t..   Per segment: number, word (every 2nd tick), load, who pushes it and how often, who pulls it."""
import collections, os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
def draw(graph, loads):
    words, arrows = graph; up = collections.defaultdict(list); pulls = collections.defaultdict(list)
    for (v, kind, s), n in arrows.items(): (up if kind == 'push' else pulls)[v].append((n, s))
    main = {v: max(p)[1] for v, p in up.items()}; seen = set(); start = [min(t for t in range(len(w)) if w[t] == '1' and w[t - 2] == '0') // 2 for w in words]
    near = collections.defaultdict(set); [(near[v].add(s), near[s].add(v)) for v, _, s in arrows]
    def show(v, deep):
        if v in seen: return
        seen.add(v); kids = sorted(k for k in main if main[k] == v)
        print(f"{'  ' * deep}{v:<3}{words[v][::2]} load {loads[v] if loads else '?':<3} partners {len(near[v])}  pushed", ' '.join(f'{n}x{s}' for n, s in sorted(up[v], reverse=True)) or '-', ' pulled', ' '.join(f'{n}x{s}' for n, s in sorted(pulls[v], reverse=True)) or '-')
        for i, k in enumerate(kids): show(k, deep + (len(kids) > 1))
    for v in range(len(words)):
        if v not in main: show(v, 0)
    for v in range(len(words)): show(v, 0)
if __name__ == '__main__':
    for f in sys.argv[2:]:
        g, l = (graphs.parse(open(f).read()), None) if f.endswith('.t') else graphs.look(os.path.abspath(sys.argv[1]), f); print(f'== {os.path.basename(f)}: {len(g[0])} segments, loads', *sorted(l or [], reverse=True)); draw(g, l)
