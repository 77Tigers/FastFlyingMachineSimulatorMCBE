"""Fewest sticky drops (sticky pushes) per +1 cycle in the relaxed move game.

python mindrops.py KINDS W H : finds the advancing SCC(s) and, over all states in them, the cycle
with net shift +1 that uses the fewest sticky pushes (each needs the hold trick in the real sim),
breaking ties by the number of moves. 0-1 style Dijkstra over (state, shift)."""
import heapq
import sys
import movegame as mg


def main():
    kinds, W, H = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    import itertools
    cells = [(x, y) for x in range(W) for y in range(H)]
    states = set()
    for pl in itertools.permutations(cells, len(kinds)):
        st = [(k, x, y) for k, (x, y) in zip(kinds, pl)]
        if min(x for _, x, _ in st) == 0:
            states.add(mg.norm(st)[0])
    states = sorted(states)
    idx = {s: i for i, s in enumerate(states)}
    adj = [[] for _ in states]
    radj = [[] for _ in states]
    for i, s in enumerate(states):
        for n, sh, lab in mg.moves(s, W, H):
            j = idx[n]
            drop = 1 if (lab[3] == "push" and mg.FACE[lab[0]][2]) else 0
            adj[i].append((j, sh, lab, drop))
            radj[j].append(i)
    # states on some cycle with positive shift: restrict to states that can reach themselves
    # with shift +1; do a Dijkstra from each candidate start in a small sample of SCC members
    best = None
    # candidate starts: states with an outgoing positive-shift edge
    starts = [i for i in range(len(states)) if any(sh > 0 for _, sh, _, _ in adj[i])]
    print(len(states), "states;", len(starts), "states with a forward edge", flush=True)
    for s0 in starts:
        dist = {(s0, 0): (0, 0)}
        prev = {}
        pq = [(0, 0, s0, 0)]
        found = None
        while pq:
            d, m, v, sh = heapq.heappop(pq)
            if dist.get((v, sh)) != (d, m):
                continue
            if best is not None and (d, m) >= best[0]:
                break
            if v == s0 and sh == 1:
                found = (d, m); break
            for w, esh, lab, drop in adj[v]:
                nsh = sh + esh
                if nsh < -1 or nsh > 1:
                    continue
                nd = (d + drop, m + 1)
                if nd < dist.get((w, nsh), (99, 999)):
                    dist[(w, nsh)] = nd
                    prev[(w, nsh)] = ((v, sh), lab)
                    heapq.heappush(pq, (nd[0], nd[1], w, nsh))
        if found and (best is None or found < best[0]):
            path, k = [], (s0, 1)
            while k != (s0, 0):
                pk, lab = prev[k]
                path.append(lab); k = pk
            best = (found, s0, path[::-1])
            print("best so far: drops", found[0], "moves", found[1], flush=True)
    if best is None:
        print("no advancing cycle")
        return
    (d, m), s0, path = best
    print(f"fewest drops {d}, moves {m}; start {states[s0]}")
    for lab in path:
        print("  ", lab)


if __name__ == "__main__":
    main()
