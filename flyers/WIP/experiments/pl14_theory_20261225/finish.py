"""Makes a real flyer out of a state of core.py: finish.py FLYER STATE OUT.flyer [--near 0] [--free 0,1] [options of exact_layout.py]
exact_layout.py knows what core.py leaves out (power at a wrong time, what an observer faces besides). It gets the blocks and lanes of the state, may change what each block is (and with --near where), and writes the flyer."""
import sys, json, random, argparse, collections, types
import view as V, exact_layout as E, core as C
a = argparse.ArgumentParser(); add = a.add_argument; add('flyer'); add('state'); add('out'); add('--near', type=int, default=0); add('--shift', type=int, default=0); add('--free'); add('--pl', type=int, default=14); add('--time', type=float, default=80); add('--jobs', type=int, default=8); add('--seed', type=int, default=0); add('--off', nargs='*', default=[]); add('--hard', action='store_true'); a = a.parse_args()
w, W = V.world(a.flyer); old = json.load(open(a.state)); lanes = old['lanes']; every = V.pistons(w, W); assert len(lanes) == len(every) and len(old['cells']) == len(W.segments), 'not all segments are there yet'
n = len(W.segments); cells = [(int(s), {v: k for k, v in C.KIND.items()}[k], *c) for s, v in old['cells'].items() for c, k in v]
turns = [g for g in E.symmetry(w, W) if g.names == list(range(n))][:1]; to_rep = {s: turns[0] for s in range(n)}
state = dict(cells=cells, pistons=[(d, (*l, at[2])) for d, at, l in zip(w['pistons'], w['at'], lanes)])
b = types.SimpleNamespace(**{**vars(a), **dict(exe=V.EXE, no_hint=False, verbose=False, fewest=False, pieces=False, pin=None, slick=False, relays=True, quiet=False, set='', case=None, rounds=0)})
free = sorted(map(int, a.free.split(','))) if a.free else list(range(n))
found, total, loads = E.solve(b, random.Random(a.seed), w, W, turns, list(range(n)), to_rep, state, free)
if total is not None:
    E.write(b, found); print('loads', loads)
