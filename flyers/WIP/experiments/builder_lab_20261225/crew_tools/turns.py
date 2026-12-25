"""turns.py STEPS SEEDS OLD NEW.. [--only REGEX] [--first SEED] [--args "..."]: builds the graphs with every exe in turns (old, new, new, old) and compares
processor cycles (all threads), clock time and weight per segment (clock: with an exe made by span.py what it would be if nothing else ran: the cycles of the slowest chain of builders that wait for each other), paired per graph and seed. An exe is a path, with settings in front if wanted: NAME=1,OTHER=2@path.
CORES=f000 in the environment: only these processors (a bit each)."""
import argparse, ctypes, glob, hashlib, json, math, os, re, statistics as st, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__))
arg = argparse.ArgumentParser(description=__doc__); arg.add_argument('steps', type=int); arg.add_argument('seeds', type=int); arg.add_argument('exes', nargs='+')
arg.add_argument('--only', default=''); arg.add_argument('--first', type=int, default=1); arg.add_argument('--args', default=''); arg.add_argument('--rows', help='append every build to this file, for show.py'); arg.add_argument('--once', action='store_true', help='every exe once per seed, in an order that changes'); a = arg.parse_args()
arg_cores = os.environ.get('CORES')
if arg_cores: ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1), ctypes.c_size_t(int(arg_cores, 16)))  # the builds inherit it
def run(exe, graph, seed, folder):
    sets, path = exe.rsplit('@', 1) if '@' in exe else ('', exe); out = os.path.join(folder, 'x.flyer')
    if os.path.exists(out): os.remove(out)
    env = dict(os.environ, **dict(s.split('=') for s in sets.split(',') if s)); began = time.perf_counter()
    p = subprocess.Popen([os.path.abspath(path), 'build', '--timing', graph, '--steps', str(a.steps), '--seed', str(seed), '-o', out, *a.args.split()], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    said = p.communicate()[0]; clock = time.perf_counter() - began; cycles = ctypes.c_uint64(); ctypes.windll.kernel32.QueryProcessCycleTime(ctypes.c_void_p(int(p._handle)), ctypes.byref(cycles))
    loads = re.search(r'loads \[(.*?)\]', said); loads = [int(x) for x in loads[1].split(', ')] if loads else []
    span = [int(x) for x in re.findall(r'SPAN (\d+)', said)]
    return cycles.value / 1e9, span[-1] / 1e9 if span else clock, sum(loads) / len(loads) if loads else float('nan'), hashlib.sha256(open(out, 'rb').read()).hexdigest() if os.path.exists(out) else said[-300:]
def mean(l): return st.mean(l), st.stdev(l) / len(l) ** .5 if len(l) > 1 else 0
total = {e: [] for e in a.exes[1:]}
with tempfile.TemporaryDirectory() as folder:
    for graph in sorted(glob.glob(os.path.join(here, '..', 'graphs', '*.t'))):
        name = os.path.basename(graph)[:-2]
        if not re.search(a.only, name): continue
        got = {e: [] for e in a.exes}
        for seed in range(a.first, a.first + a.seeds):
            order = a.exes if a.once and seed % 2 else a.exes[::-1] if a.once else a.exes + a.exes[::-1]
            now = {e: [] for e in a.exes}
            for e in order:
                now[e].append(run(e, graph, seed, folder))
                if a.rows: open(a.rows, 'a').write(json.dumps([name, seed, e, *now[e][-1]]) + '\n')
            for e in a.exes: got[e].append(now[e])
        base = got[a.exes[0]]; flat = lambda rows, k: [r[k] for row in rows for r in row]
        for e in a.exes[1:]:
            ratio = [[math.log(sum(r[k] for r in new) / sum(r[k] for r in old)) for old, new in zip(base, got[e])] for k in (0, 1)]
            weight = [st.mean(r[2] for r in new) - st.mean(r[2] for r in old) for old, new in zip(base, got[e])]
            same = all(len({r[3] for r in old + new}) == 1 for old, new in zip(base, got[e]))
            total[e].append([st.mean(ratio[0]), st.mean(ratio[1]), st.mean(weight)])
            print(f'{name:26} {e.replace("target/x/", "") if len(a.exes) > 2 else "":12} cpu {st.mean(flat(base, 0)):6.1f}G x{math.exp(st.mean(ratio[0])):.3f}  clock {st.mean(flat(base, 1)):5.2f} x{math.exp(st.mean(ratio[1])):.3f}  '
                  + ('same' if same else f'weight {st.mean(flat(base, 2)):.2f} {mean(weight)[0]:+.2f} +- {mean(weight)[1]:.2f}'), flush=True)
for e, rows in total.items():
    if rows: c, t, w = [mean([r[k] for r in rows]) for k in range(3)]; print(f'all {e}: cpu x{math.exp(c[0]):.3f} +- {c[1]:.3f}, clock x{math.exp(t[0]):.3f} +- {t[1]:.3f}, weight {w[0]:+.3f} +- {w[1]:.3f}')
