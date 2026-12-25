"""Two different engines that grow together: mixes.py EXE OUT MINUTES FLYER FLYER..
For every two engines (also one with itself) and every pair of arrows that make the same kind and number of moves between segments that move alike: the two sources change places, so each engine makes those moves for the other one.
See screen.py for what happens to them."""
import itertools, os, sys
import grow, screen
exe, out, minutes, flyers = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4:]; E = {}
for f in flyers:
    starts, jobs = grow.read(exe, f); E[os.path.basename(f)[:-6]] = (starts, {(v, k, s): m for v, j in enumerate(jobs) for (k, s, _), m in j.items()})
graphs = {}
for (a, (sa, ja)), (b, (sb, jb)) in itertools.combinations_with_replacement(E.items(), 2):
    n = len(sa)
    for turn in range(0, 12, 2):  # b so much later: only what fits the arrows counts
        sc = [(s + turn) % 12 for s in sb]
        for (va, ka, ia), ma in ja.items():
            for (vb, kb, ib), mb in jb.items():
                if (ka, ma, sa[va], sa[ia]) != (kb, mb, sc[vb], sc[ib]) or a == b and va > vb: continue
                g = {**ja, **{(v + n, k, s + n): m for (v, k, s), m in jb.items()}}; del g[va, ka, ia], g[vb + n, kb, ib + n]; g[va, ka, ib + n] = ma; g[vb + n, kb, ia] = mb
                graphs[f'{a}+{b}: {ia}{"<>"[ka == "push"]}{va} with {ib}{"<>"[kb == "push"]}{vb}'] = (sa + sc, g, 2)
screen.run(exe, out, minutes, graphs)
