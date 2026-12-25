"""Builds the graphs of graphs.txt (NAME = `seg:WORD ..; src p|l victim [MOVES], ..`, as designs.py of five_directions; p pushes, l pulls) on two cores:
build.py EXE OUT SECONDS STEPS SEED_FROM SEED_TO [NAME or START* ..]   Goes on where it stopped (OUT/log.jsonl). With STEPS 0 it only shows the table, for what is in the log: per graph and steps the blocks above 14 in all
(mean +- error, least), PL, sum, and the average load of every segment by name."""
import sys, os, re, json, subprocess, time, statistics as st, ctypes, fnmatch
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here + '/../five_directions_20261224')
import light_back as L
exe, out = os.path.abspath(sys.argv[1]), sys.argv[2]; seconds, steps, a, b = map(int, sys.argv[3:7]); want = sys.argv[7:] or ['*']; os.makedirs(out, exist_ok=True); end = time.time() + seconds; log = out + '/log.jsonl'
k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(int(os.environ.get('MASK', '3'), 0)))
graphs = dict(re.match(r'(\S+)\s*=\s*(.*)', l).groups() for l in open(here + '/graphs.txt') if '=' in l and l[0] != '#'); graphs = {n: g for n, g in graphs.items() if any(fnmatch.fnmatch(n, w) for w in want)}
rows = [json.loads(l) for l in open(log)] if os.path.exists(log) else []; have = {(r['name'], r['steps'], r['seed'], r['graph']) for r in rows}
def one(job):
    seed, name = job; g = graphs[name]
    if time.time() > end or (name, steps, seed, g) in have: return
    names, words, arrows = L.parse(g); made = {}
    for v, _, _, m in arrows: made[v] = made.get(v, 0) + int(m)
    bad = {names[v]: made.get(v, 0) for v in range(len(names)) if made.get(v, 0) != 4}
    if bad: print(name, 'moves', bad); return
    p = f'{out}/{name}_{steps}_{seed}'; open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {s} {m}' for v, k, s, m in arrows]) + '\n'); t = time.time()
    said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True); said = said.stdout + said.stderr; m = re.search(r'loads \[(.*?)\]', said)
    r = dict(name=name, steps=steps, seed=seed, graph=g, loads=list(map(int, m[1].split(', '))) if m else None, clean='0 problems' in said, took=round(time.time() - t, 1), said=None if m else said.strip()[:200]); rows.append(r); open(log, 'a').write(json.dumps(r) + '\n')
if steps:
    with ThreadPoolExecutor(int(os.environ.get('JOBS', 2))) as pool: list(pool.map(one, [(s, n) for s in range(a, b + 1) for n in graphs]))
table = []
for n, g in graphs.items():
    for s in sorted({r['steps'] for r in rows if r['name'] == n and r['graph'] == g}):
        got = [r for r in rows if r['name'] == n and r['graph'] == g and r['steps'] == s]; ok = [r for r in got if r['loads']]
        if not ok: table.append((999, f'{n:26} {s:6} 0 of {len(got)} built: {got[0]["said"][-110:]}')); continue
        o = [sum(max(0, l - 14) for l in r['loads']) for r in ok]; names = L.parse(g)[0]; best = min(ok, key=lambda r: (sum(max(0, l - 14) for l in r['loads']), sum(r['loads'])))
        table.append((st.mean(o), f"{n:26} {s:6} above {st.mean(o):5.1f} +- {st.stdev(o) / len(o) ** .5 if len(o) > 1 else 0:3.1f} least {min(o):2} (seed {best['seed']}) of {len(ok)}/{len(got)}{'' if all(r['clean'] for r in ok) else ' PROBLEMS'}  PL {min(max(r['loads']) for r in ok)}  sum {st.mean(sum(r['loads']) for r in ok):6.1f} | " + ' '.join(f"{x} {st.mean(r['loads'][i] for r in ok):.1f}" for i, x in enumerate(names)) + f"  {st.mean(r['took'] for r in ok):.0f} s"))
for _, l in sorted(table): print(l)
