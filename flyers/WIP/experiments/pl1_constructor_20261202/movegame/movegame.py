"""PL1 move game: the push limit 1 move law with power and timing relaxed.

Blocks sit in the X-Y plane (one Z layer). A move is instantaneous:
  push: a piston at p facing f, a block at p+f and p+2f empty  -> the block goes to p+2f
  pull: a sticky piston at p facing f, p+f empty, a block at p+2f -> the block goes to p+f
(the move law `turn_step1` in formal/Formal/PL1/Move.lean; arms, power and timing ignored,
and a sticky piston may push without pulling back, which `install_sticky_held` realises).

Question: can a machine that contains a non-piston block (`O`, e.g. an observer) advance in X
forever? We look for a cycle of moves that returns to the same shape shifted by +1 in X,
inside a box of width W (X span) and lanes Y in [0, H).

Usage: python movegame.py KINDS W H [--strict]   e.g.  python movegame.py PQOUD 4 4
--strict: a sticky piston only pulls (a short pulse would pull a pushed block straight back),
a plain piston only pushes.
Kinds: P (+X piston), Q (sticky -X), U (sticky +Y), D (sticky -Y), u (+Y), d (-Y), O (other).
"""
import itertools
import sys

FACE = {"P": (1, 0, False), "Q": (-1, 0, True), "U": (0, 1, True), "D": (0, -1, True),
        "u": (0, 1, False), "d": (0, -1, False), "p": (1, 0, False), "q": (-1, 0, False)}


def norm(state):
    """Shift so min x = 0; return (normalized state, shift)."""
    mx = min(x for _, x, _ in state)
    return tuple(sorted((k, x - mx, y) for k, x, y in state)), mx


def moves(state, W, H):
    occ = {(x, y): i for i, (k, x, y) in enumerate(state)}
    out = []
    for i, (k, x, y) in enumerate(state):
        if k not in FACE:
            continue
        fx, fy, sticky = FACE[k]
        a, b = (x + fx, y + fy), (x + 2 * fx, y + 2 * fy)
        # push: block at a goes to b (strict: only plain pistons push and leave the block)
        if a in occ and b not in occ and 0 <= b[1] < H and not (STRICT and sticky):
            out.append((i, occ[a], b, "push"))
        # pull: block at b goes to a
        if sticky and a not in occ and b in occ and 0 <= a[1] < H:
            out.append((i, occ[b], a, "pull"))
    res = []
    for i, j, dest, how in out:
        new = list(state)
        kj = state[j][0]
        new[j] = (kj, dest[0], dest[1])
        n, sh = norm(new)
        if max(x for _, x, _ in n) < W:
            res.append((n, sh, (state[i][0], state[i][1], state[i][2], how, kj)))
    return res


STRICT = False


def main():
    global STRICT
    STRICT = "--strict" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--strict"]
    kinds, W, H = args[0], int(args[1]), int(args[2])
    cells = [(x, y) for x in range(W) for y in range(H)]
    states = set()
    for pl in itertools.permutations(cells, len(kinds)):
        st = [(k, x, y) for k, (x, y) in zip(kinds, pl)]
        if min(x for _, x, _ in st) != 0:
            continue
        states.add(norm(st)[0])
    states = sorted(states)
    idx = {s: i for i, s in enumerate(states)}
    adj = [[] for _ in states]
    for i, s in enumerate(states):
        for n, sh, lab in moves(s, W, H):
            adj[i].append((idx[n], sh, lab))
    print(f"{len(states)} states, {sum(map(len, adj))} edges", flush=True)
    # SCCs (iterative Tarjan)
    index, low, on, stack, comp = {}, {}, set(), [], [-1] * len(states)
    c = 0
    counter = 0
    for root in range(len(states)):
        if root in index:
            continue
        work = [(root, 0)]
        while work:
            v, pi = work.pop()
            if pi == 0:
                index[v] = low[v] = counter; counter += 1
                stack.append(v); on.add(v)
            recurse = False
            for k in range(pi, len(adj[v])):
                w = adj[v][k][0]
                if w not in index:
                    work.append((v, k + 1)); work.append((w, 0)); recurse = True; break
                elif w in on:
                    low[v] = min(low[v], index[w])
            if recurse:
                continue
            if low[v] == index[v]:
                while True:
                    w = stack.pop(); on.discard(w); comp[w] = c
                    if w == v:
                        break
                c += 1
            if work:
                u = work[-1][0]
                low[u] = min(low[u], low[v])
    # potential check: a cycle with positive total shift exists in an SCC iff the shifts are
    # not a potential difference there
    found = None
    pot = {}
    for v in range(len(states)):
        if v in pot:
            continue
        pot[v] = 0
        todo = [v]
        while todo and found is None:
            a = todo.pop()
            for w, sh, lab in adj[a]:
                if comp[w] != comp[a]:
                    continue
                if w not in pot:
                    pot[w] = pot[a] + sh
                    todo.append(w)
                elif pot[w] != pot[a] + sh:
                    found = (a, w)
                    break
        if found:
            break
    if not found:
        print("no advancing cycle")
        return
    a, w = found
    print("advancing cycle exists in SCC", comp[a])
    # extract an explicit cycle with net shift +1 (BFS in the SCC over (state, shift))
    start = a
    from collections import deque
    prev = {(start, 0): None}
    dq = deque([(start, 0)])
    goal = None
    while dq:
        v, s = dq.popleft()
        if v == start and s > 0 and goal is None:
            goal = (v, s); break
        for w2, sh, lab in adj[v]:
            if comp[w2] != comp[start]:
                continue
            key = (w2, s + sh)
            if abs(s + sh) > 3 or key in prev:
                continue
            prev[key] = ((v, s), lab)
            dq.append(key)
    if goal is None:
        print("could not extract a positive cycle with |shift|<=3")
        return
    path = []
    k = goal
    while prev[k] is not None:
        (pk, lab) = prev[k]
        path.append((lab, states[k[0]], k[1]))
        k = pk
    path.reverse()
    print("start:", states[start])
    for lab, st, s in path:
        print(f"  {lab}  -> shift {s}: {st}")


if __name__ == "__main__":
    main()
