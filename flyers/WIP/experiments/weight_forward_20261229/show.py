"""One line per segment of the best graph of the K-th cores of cores.py: show.py K.. Writes out/core_K.t too."""
import os, sys
ks = [int(k) for k in sys.argv[1:]]; sys.argv = sys.argv[:1]; import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): import cores
sys.path.append(os.path.join(cores.HERE, '..', '..', '..', '..', 'tools')); import graphs
for K in ks:
    v = sorted(cores.cores.items(), key=lambda c: min(x[:2] for x in c[1]))[K][1]; m, n, l, w, a, H = min(v, key=lambda x: x[:2]); print(f'core {K}: {m} too many, {n} segments, loads {l}')
    for i in range(n): print(f'  {i} {l[i]:2} {w[i]}  by', ' '.join(f'{"<" if k == "pull" else ">"}{s}x{c}' for (x, k, s), c in a if x == i))
    open(f'out/core_{K}.t', 'w').write(graphs.text((list(w), dict(a))))
