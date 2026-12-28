"""How much do the engines of a joined flyer have to do with each other? links.py EXE FLYER..  Prints the loads and all arrows between the two halves. Which segment came from which engine is read off
the graph: the two groups with the fewest moves between them (tried from every pair of starts, so this is a guess for flyers that grew together)."""
import itertools, json, os, subprocess, sys
import collections
def cut(n, arrows):
    w = collections.Counter()
    for s, d, k, m in arrows: w[min(s, d), max(s, d)] += m
    best = None
    for start in range(n):
        side = {start}
        while len(side) < n // 2:  # the one that hangs on it most
            side.add(max((i for i in range(n) if i not in side), key=lambda i: (sum(w[min(i, j), max(i, j)] for j in side), -i)))
        for _ in range(4):  # change places while that helps
            price = lambda side: sum(m for (a, b), m in w.items() if (a in side) != (b in side))
            now = min(((side - {a}) | {b} for a in side for b in set(range(n)) - side), key=price)
            if price(now) >= price(side): break
            side = now
        if best is None or price(side) < best[0]: best = (price(side), side)
    return best
if __name__ == '__main__':
    for f in sys.argv[2:]:
        text = subprocess.run([os.path.abspath(sys.argv[1]), 'timing', f], capture_output=True, text=True).stdout.splitlines(); loads = json.loads(text[0][6:])
        arrows = [(int(p[3]), int(p[1]), p[2], int(p[4])) for p in map(str.split, text) if p[0] == 'arrow']; moves, side = cut(len(loads), arrows)
        print(os.path.basename(f), 'moves across:', moves, '|', [loads[i] for i in sorted(side)], [l for i, l in enumerate(loads) if i not in side], [f'{s} {k} {d} {m}' for s, d, k, m in arrows if (s in side) != (d in side)])
