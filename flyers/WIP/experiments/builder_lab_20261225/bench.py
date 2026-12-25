"""How good and how fast is a builder? bench.py EXE GRAPHS_DIR STEPS SEEDS [--jobs 2] [--only TEXT] [--same OTHER.json] [--out FILE.json]
Builds every timing GRAPHS_DIR/*.t with SEEDS seeds and prints per graph: the average weight per segment, the mean PL, and the CPU seconds of a build (all its threads together, so it matters little how busy the computer is; still
compare speeds only when nothing else runs, or one after the other). --same OTHER.json (an --out of another run): the difference per graph, paired by seed, with its error, and whether the flyers are exactly the same."""
import argparse, ctypes, glob, hashlib, json, os, re, statistics as st, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
def cpu(p):
    t = [wintypes.FILETIME() for _ in range(4)]; ctypes.windll.kernel32.GetProcessTimes(wintypes.HANDLE(int(p._handle)), *map(ctypes.byref, t)); return sum((x.dwHighDateTime << 32 | x.dwLowDateTime) for x in t[2:]) / 1e7
def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('exe'); add('graphs'); add('steps', type=int); add('seeds', type=int); add('--jobs', type=int, default=2); add('--only', default=''); add('--same'); add('--out'); a = arg.parse_args(); exe = os.path.abspath(a.exe)
    files = [f for f in sorted(glob.glob(a.graphs + '/*.t')) if a.only in f]
    with tempfile.TemporaryDirectory() as d:
        def one(j):
            f, seed = j; name = os.path.basename(f)[:-2]; o = f'{d}/{name}_{seed}.flyer'; p = subprocess.Popen([exe, 'build', '--timing', f, '--steps', str(a.steps), '--seed', str(seed), '-o', o], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            said = p.communicate()[0]; m = re.search(r'loads \[(.*?)\]', said); l = list(map(int, m[1].split(', '))) if m else None
            return dict(graph=name, seed=seed, weight=sum(l) / len(l) if l else None, pl=max(l) if l else None, cpu=cpu(p), flyer=hashlib.sha256(open(o, 'rb').read()).hexdigest() if os.path.exists(o) else None)
        with ThreadPoolExecutor(a.jobs) as pool: rows = list(pool.map(one, [(f, s) for s in range(1, a.seeds + 1) for f in files]))
    if a.out: json.dump(rows, open(a.out, 'w'))
    old = {(r['graph'], r['seed']): r for r in json.load(open(a.same))} if a.same else {}; per = []
    for g in dict.fromkeys(r['graph'] for r in rows):
        mine = [r for r in rows if r['graph'] == g]; ok = [r for r in mine if r['weight']]; line = f"{g:32} weight {st.mean(r['weight'] for r in ok):6.2f}  PL {st.mean(r['pl'] for r in ok):5.1f}  {st.mean(r['cpu'] for r in mine):6.2f} s" if ok else f'{g:32} not built'
        both = [(r, old[g, r['seed']]) for r in ok if (g, r['seed']) in old and old[g, r['seed']]['weight']]
        if both:
            w = [r['weight'] - o['weight'] for r, o in both]; c = sum(r['cpu'] for r, _ in both) / max(1e-9, sum(o['cpu'] for _, o in both)); per.append((st.mean(w), c)); err = st.stdev(w) / len(w) ** .5 if len(w) > 1 else 0
            line += f"  | {st.mean(w):+.2f} +- {err:.2f}, time x{c:.2f}" + (', same flyers' if all(r['flyer'] == o['flyer'] for r, o in both) else '')
        print(line + ('' if len(ok) == len(mine) else f'  ({len(mine) - len(ok)} not built)'))
    if per: m = [p[0] for p in per]; print(f"over all graphs: weight {st.mean(m):+.3f} +- {(st.stdev(m) / len(m) ** .5 if len(m) > 1 else 0):.3f} per segment, time x{st.geometric_mean(p[1] for p in per):.3f}")
if __name__ == '__main__': main()
