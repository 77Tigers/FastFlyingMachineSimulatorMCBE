"""What the push loop at the back of a flyer weighs, per lap: budget.py FLYER..   Follows from every segment the one that pushes it most often until that closes. Per loop: segments, laps, blocks per lap, pistons per lap at the busiest moment
of each, pushes and pulls that the loop gives to others, pulls it gets from others, loads. PL14 at 3 segments per lap: blocks + pistons at most 42 per lap."""
import sys, re, subprocess, collections, os
import partners as Q
EXE = Q.P.exe
def loops(f):
    t = subprocess.run([EXE, 'timing', f], capture_output=True, text=True).stdout; words = re.findall(r'^word (\d+)', t, re.M); arrows = [(int(v), k, int(s), int(c)) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', t, re.M)]
    if not words or len(words[0]) != 12 or any(w.count('1') != 4 for w in words): return
    seg = [(int(l), int(g) + int(p), int(q)) for l, g, p, q in re.findall(r'load (\d+) = (\d+) glue \+ (\d+) power \+ (\d+) pistons', subprocess.run([EXE, 'pistons', f], capture_output=True, text=True).stdout)]
    if len(seg) != len(words): return
    by = {v: max((a for a in arrows if a[0] == v and a[1] == 'push'), key=lambda a: a[3], default=(0, 0, None, 0))[2] for v in range(len(words))}; seen = set()
    for v in range(len(words)):
        path = []
        while v is not None and v not in path: path.append(v); v = by[v]
        if v is None: continue
        ring = path[path.index(v):]; key = frozenset(ring)
        if key in seen: continue
        seen.add(key); laps = sum((Q.mean(words[b]) - Q.mean(words[a])) * 3 % 12 for a, b in zip(ring, ring[1:] + ring[:1])) / 12; n = len(ring)
        out = lambda k: sum(c for w, kk, s, c in arrows if kk == k and s in key and w not in key); got = sum(c for w, kk, s, c in arrows if kk == 'pull' and w in key and s not in key); own = sum(c for w, kk, s, c in arrows if kk == 'pull' and w in key and s in key)
        yield dict(ring=ring, laps=laps, blocks=sum(seg[i][1] for i in ring), pistons=sum(seg[i][2] for i in ring), loads=sorted((seg[i][0] for i in ring), reverse=True), pushes=out('push'), pulls=out('pull'), got=got, own=own, words=[words[i] for i in ring], size=len(words), over=sum(max(0, s[0] - 14) for s in seg), segs=[seg[i] for i in ring])
if __name__ == '__main__':
    rows = []
    for f in sys.argv[1:]:
        for r in loops(f): rows.append((r['blocks'] / r['laps'] if r['laps'] else 0, os.path.basename(f)[:-6], r))
    for b, name, r in sorted(rows, key=lambda x: sum(x[2]['loads']) / len(x[2]['ring'])): print(f"{name[:38]:38} ring {len(r['ring'])} laps {r['laps']:.1f} blocks/seg {r['blocks'] / len(r['ring']):.2f} pistons/seg {r['pistons'] / len(r['ring']):.2f} gives {r['pushes']}p {r['pulls']}l gets {r['got']}l own {r['own']}l mean {sum(r['loads']) / len(r['ring']):.2f} {r['loads']}")
