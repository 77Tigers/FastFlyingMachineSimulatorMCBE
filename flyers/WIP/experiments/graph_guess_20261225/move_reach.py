"""Moves reach from one segment to those that push it, exactly: move_reach.py FLYER VICTIM BACK FREE OUT [PULLBACK] [--near N] [--pl N] [--time S] [--shift N]   All pushers of VICTIM go BACK blocks backwards (its puller PULLBACK blocks), every other piston stays where it is (within --shift), and
tools/exact_layout.py looks for blocks of the FREE segments (0,2,3) for that."""
import sys, os, json, subprocess, argparse, random
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(here + '/../../../..'); sys.path.insert(0, root + '/tools'); import exact_layout as E
p = argparse.ArgumentParser(); [p.add_argument(x) for x in ('flyer', 'victim', 'back', 'free', 'out')]; p.add_argument('pullback', nargs='?', default='0'); p.add_argument('--near', type=int, default=2); p.add_argument('--pl', type=int, default=14); p.add_argument('--time', type=float, default=60); p.add_argument('--shift', type=int, default=0); p.add_argument('--hard', action='store_true'); p.add_argument('--off', nargs='*', default=[]); p.add_argument('--seed', type=int, default=0)
o = p.parse_args(); a = argparse.Namespace(flyer=o.flyer, near=o.near, shift=o.shift, pl=o.pl, time=o.time, exe=root + '/target/release/graph-construct.exe', jobs=2, seed=o.seed, out=o.out, verbose=False, hard=o.hard, fewest=False, pieces=False, case=None, slick=False, relays=False, quiet=False, no_hint=False, off=o.off, set='')
w = json.loads(subprocess.run([a.exe, 'world', a.flyer], capture_output=True, text=True, check=True).stdout); W = E.World(w); turns = E.symmetry(w, W)[:1]; rep = list(range(len(W.segments))); v = int(o.victim)
state = dict(cells=w['cells'], pistons=[(d, (at[0], at[1], at[2] - (int(o.pullback) if d['sticky'] else int(o.back)) * (d['victim'] == v))) for d, at in zip(w['pistons'], w['at'])])
import contextlib, io
hush = io.StringIO()
with contextlib.redirect_stdout(hush): found, total, new = E.solve(a, random.Random(o.seed), w, W, turns, rep, {s: turns[0] for s in rep}, state, sorted(map(int, o.free.split(','))))
said = [l for l in hush.getvalue().split('\n') if ' s: free' in l]; print(f'back {o.back} pull {o.pullback} free {o.free} near {o.near} pl {o.pl}:', said[-1][:200] if said else new)
if total is not None: E.write(a, found)
