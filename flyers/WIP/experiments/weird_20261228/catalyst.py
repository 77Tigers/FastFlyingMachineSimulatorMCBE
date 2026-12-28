"""Do blocks that the builder does not use help? catalyst.py FLYER LIMIT NEAR SECONDS PARALLEL OPTIONS..  (options of tools/exact_layout.py, '' for none, joined by +: --slick, --relays, --slick+--relays)
For every segment above LIMIT: may it weigh LIMIT if it and its partners may change within NEAR blocks, and nobody else gets heavier than now? -> out/catalyst.txt"""
import os, re, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs
EXE = os.path.join(ROOT, 'target/release/gc-world.exe'); f, limit, near, seconds, par = os.path.abspath(sys.argv[1]), *map(int, sys.argv[2:6]); g, loads = graphs.look(EXE, f); links = [(v, s) for v, _, s in g[1]]
def ask(j):
    s, o = j; free = sorted({s} | {x for l in links if s in l for x in l}); aim = ','.join(f'{x}:{limit if x == s else max(l, limit)}' for x, l in enumerate(loads)); out = os.path.join(HERE, 'out', f'cat_{os.path.basename(f)[:-6]}_{s}{o.replace("+", "")}_{near}.flyer'); b = time.time()
    t = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/exact_layout.py'), f, '--free', ','.join(map(str, free)), '--near', str(near), '--pl', str(max(loads)), '--aim', aim, '--lazy', '--exe', EXE, '--jobs', '1', '--time', str(seconds), '--out', out, *[x for x in o.split('+') if x]], capture_output=True, text=True)
    m = re.findall(r'INFEASIBLE|UNKNOWN|FEASIBLE|OPTIMAL', t.stdout); return f'{os.path.basename(f)[:-6]} segment {s} ({loads[s]}, {len(free)} free) to {limit}, near {near} {o or "usual blocks"}: {m[-1] if m else (t.stdout + t.stderr)[-200:]} {time.time() - b:.0f} s' + (' FOUND ' + out if os.path.exists(out) else '')
J = [(s, o) for s, l in enumerate(loads) if l > limit for o in sys.argv[6:]]
with ThreadPoolExecutor(par) as p, open(os.path.join(HERE, 'out/catalyst.txt'), 'a') as log:
    for line in p.map(ask, J): print(line, flush=True); log.write(line + '\n'); log.flush()
