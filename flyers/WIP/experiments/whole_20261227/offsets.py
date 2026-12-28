"""How far ahead a source lies of its victim, per kind of link, in real flyers: offsets.py FLYER..   x is the middle of a segment's blocks, in the middle of its cycle. Kind: push or pull, and how many units of 2 ticks later the source begins that move's partner (the lag between the two words)."""
import collections, json, statistics as st, subprocess, sys
from thin import graphs, EXE
def middles(f, words):
    w = json.loads(subprocess.run([EXE, 'world', f], capture_output=True, text=True, check=True).stdout); c = len(words[0]); xs = collections.defaultdict(list); [xs[s].append((x, y, z)) for s, _, y, z, x in w['cells']]
    out = []
    for s in range(len(words)):
        made = 0; add = 0
        for t in range(c): add += made; made += words[s][t] == '1'
        out.append((sum(p[0] for p in xs[s]) / len(xs[s]) + add / c - 0, sum(p[1] for p in xs[s]) / len(xs[s]), sum(p[2] for p in xs[s]) / len(xs[s])))
    return out
if __name__ == '__main__':
    d = collections.defaultdict(list); side = collections.defaultdict(list)
    for f in sys.argv[1:]:
        try: words, arrows = graphs.read(EXE, f)
        except Exception as e: print(f, e); continue
        X = middles(f, words); pair = collections.defaultdict(list); [pair[v, s].append((k, n)) for (v, k, s), n in arrows.items()]
        for (v, s), ks in pair.items():
            for k, n in ks: kind = (k, n, 'both ways' if (s, v) in pair else 'one way'); d[kind].append(X[s][0] - X[v][0]); side[kind].append(abs(X[s][1] - X[v][1]) + abs(X[s][2] - X[v][2]))
    for k in sorted(d, key=str): v = sorted(d[k]); print(k, 'n', len(v), 'ahead: middle', round(st.median(v), 2), 'most between', round(v[len(v) // 10], 2), round(v[-1 - len(v) // 10], 2), '| beside', round(st.median(side[k]), 2))
