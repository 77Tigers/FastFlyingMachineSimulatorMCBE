"""Shares the reach of the arm with ALL that it is tied to: shift_front.py FLYER GROUP BACK FREE [--also V:S,..] [--near 1] [--shift 0] [--pl 14] [--time 60] [--out F]
GROUP (the body of the arm and the front beyond the twin of S) goes BACK blocks back: its blocks, all pistons that move it, and the pulls by it on others. What the arm brings (its pushes) stays, so the two that push into GROUP have to reach back instead. FREE: the segments that get new blocks."""
import sys, os, json, subprocess, argparse, random, contextlib, io
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(here + '/../../../..'); sys.path.insert(0, root + '/tools'); import exact_layout as E
p = argparse.ArgumentParser(); [p.add_argument(x) for x in ('flyer', 'group', 'back', 'free')]; p.add_argument('--near', type=int, default=1); p.add_argument('--shift', type=int, default=0); p.add_argument('--pl', type=int, default=14); p.add_argument('--time', type=float, default=60); p.add_argument('--out', default='out/shift.flyer'); p.add_argument('--off', nargs='*', default=[]); p.add_argument('--part', action='store_true'); p.add_argument('--jobs', type=int, default=2)
o = p.parse_args(); G = set(map(int, o.group.split(','))); b = int(o.back); a = argparse.Namespace(flyer=o.flyer, near=o.near, shift=o.shift, pl=o.pl, time=o.time, exe=root + '/target/release/graph-construct.exe', jobs=o.jobs, seed=0, out=o.out, verbose=False, hard=True, part=o.part, fewest=False, pieces=False, case=None, slick=False, relays=False, quiet=False, no_hint=True, off=o.off, set='')
w = json.loads(subprocess.run([a.exe, 'world', a.flyer], capture_output=True, text=True, check=True).stdout); W = E.World(w); turns = E.symmetry(w, W)[:1]; rep = list(range(len(W.segments)))
def by(d): return {s for r in d['roles'] for c in r['carry'] for s in c[1]} - {d['victim']}
moved = lambda d: d['victim'] in G or d['sticky'] and by(d) & G
if os.environ.get('SHOW'): print([(d['victim'], 'pull' if d['sticky'] else 'push', sorted(by(d)), moved(d) and 1 or 0) for d in w['pistons']])
state = dict(cells=[[s, k, y, z, x - b * (s in G)] for s, k, y, z, x in w['cells']], pistons=[(d, (at[0], at[1], at[2] - b * bool(moved(d)))) for d, at in zip(w['pistons'], w['at'])])
hush = io.StringIO()
with contextlib.redirect_stdout(hush): found, total, new = E.solve(a, random.Random(0), w, W, turns, rep, {s: turns[0] for s in rep}, state, sorted(map(int, o.free.split(','))))
said = [l for l in hush.getvalue().split('\n') if ' s: free' in l]; print(f'back {b} free {o.free} near {o.near} shift {o.shift} pl {o.pl}:', said[-1][:210] if said else new)
if total is not None: E.write(a, found)
