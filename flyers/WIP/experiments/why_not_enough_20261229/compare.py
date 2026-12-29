"""Compares ways to build the same graphs with the same steps: compare.py EXE SET SEEDS(1-3) FACTOR WAY..
SET: `tune`, `held` (never tuned on) or names; graphs of the bank and random ones from sample.py; FACTOR: times the usual steps; WAY: `now` or A=1,B=2 (environment variables of a test builder, + stands for a comma in a value; HINT=1 becomes the flyer of the bank that the
graph is from; FROM=1 starts from that flyer, BREAK=k takes the pistons of k segments out of it first, others for every seed). Two builds at a time. Shows per graph the middle level (tools/next_step.py) and against the first way the difference over the graphs.
Lines go to out/compare.jsonl; what is there already is not built again (same exe, graph, seed, factor, way)."""
import collections, concurrent.futures, glob, json, math, os, statistics as st, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..'])); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
BANK = {'tune': 'pl18_ring13_40_13 pl10_nineteen_segments_3bps pl14_twenty_one_segments_333 pl19_loop_of_6_and_chains_357 pl27_loop_of_9_and_chain_389 pl30_loop_of_5_and_chain_400 pl6_branched23_2p5',
    'held': 'pl10_twenty_one_segments_3bps pl11_nineteen_segments_3bps pl14_twenty_four_segments_333 pl14_twenty_two_segments_333 pl19_one_pulled_back_357 pl19_three_blocks_from_18_357 pl22_four_loops_of_4_375 pl28_loop_of_9_and_chain_389 pl30_nk_lat_n7 pl30_two_loops_of_5_400'}
SETS = {k: v.split() + sorted(os.path.basename(p)[:-2] for p in glob.glob(f'{HERE}/graphs/{k}_*.t')) for k, v in BANK.items()}
def timing(name):
    return next(p for p in (f'{HERE}/graphs/{name}.t', f'{HERE}/out/graphs/{name}.t') if os.path.exists(p))
def bank(name): return os.path.join(ROOT, 'flyers', 'bank', *name.split('_', 1)) + '.flyer'
def settings(way, name):
    env = {} if way == 'now' else {k: v.replace('+', ',') for k, v in (x.split('=') for x in way.split(','))}
    if env.get('HINT') == '1': env['HINT'] = bank(name)
    return env
def one(exe, name, seed, factor, way):
    words = [l for l in open(timing(name)) if l.startswith('word')]; steps = int(factor * 4_000_000 / (40 + sum(w.count('1') for w in words)))
    env = settings(way, name)
    start = ['--from', bank(name)] if env.pop('FROM', None) else []
    if 'BREAK' in env: env.setdefault('BREAK_SEED', str(seed))
    path = f'{HERE}/out/{os.getpid()}_{name}_{seed}_{abs(hash(way))}.flyer'; began = time.time()
    said = subprocess.run([exe, 'build', '--timing', timing(name), '--steps', str(steps), '--seed', str(seed), '-o', path, *start], capture_output=True, text=True, env=dict(os.environ, **env))
    loads = graphs.loads_in(said.stdout) if '(0 problems)' in said.stdout else None
    if os.path.exists(path):
        # Lighter than the flyer of the bank: kept.
        if loads and os.path.exists(bank(name)) and max(loads) < int(name.split('_')[0][2:]): os.makedirs(f'{HERE}/out/better', exist_ok=True); os.replace(path, f'{HERE}/out/better/{name}_pl{max(loads)}_{os.path.basename(path)}')
        else: os.remove(path)
    return dict(exe=os.path.basename(exe), graph=name, size=len(words), seed=seed, factor=factor, way=way, loads=loads, seconds=round(time.time() - began, 2), error=said.stderr[-200:] if not said.stdout.strip() else None)
if __name__ == '__main__':
    exe, names, (a, b), factor, ways = os.path.abspath(sys.argv[1]), sys.argv[2], map(int, sys.argv[3].split('-')), float(sys.argv[4]), sys.argv[5:]
    names = SETS.get(names) or names.split(','); log = f'{HERE}/out/compare.jsonl'
    key = lambda r: (r['exe'], r['graph'], r['seed'], r['factor'], r['way'])
    old = {key(r): r for r in map(json.loads, open(log))} if os.path.exists(log) else {}
    jobs = [(os.path.basename(exe), n, s, factor, w) for s in range(a, b + 1) for n in names for w in ways]; got = collections.defaultdict(list)
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get('JOBS', 2))) as pool, open(log, 'a') as f:
        for j, r in zip(jobs, pool.map(lambda j: old.get(j) or one(exe, *j[1:]), jobs)):
            if j not in old: f.write(json.dumps(r) + '\n'); f.flush()
            if r['error']: print('ERROR', r)
            got[r['graph'], r['way']].append(r)
    level = lambda r: next_step.level(r['loads']) if r['loads'] else 99
    mid = lambda n, w: st.median(map(level, got[n, w])); best = lambda n, w: min(map(level, got[n, w]))
    good = {n: next_step.level(graphs.look(exe, bank(n))[1]) for n in names if os.path.exists(bank(n))}
    print('ways:', *(f'\n  {k}: {w}' for k, w in enumerate(ways)), '\nsegments, bank, middle (best)')
    for n in names: print(f"{n[:34]:34} {got[n, ways[0]][0]['size']:3} {good.get(n, 0):5.2f} |", *(f'{mid(n, w):6.2f} ({best(n, w):5.2f})' for w in ways), '| s', *(f"{st.median(r['seconds'] for r in got[n, w]):5.1f}" for w in ways))
    if good: print('as light as in the bank, of', len(good) * (b - a + 1), [sum(level(r) <= good[n] + 1e-6 for n in good for r in got[n, w]) for w in ways])
    for w in ways[1:]:
        # The mean over the seeds has less noise than the middle; a build that found nothing makes the graph not count.
        d = [st.mean(map(level, got[n, w])) - st.mean(map(level, got[n, ways[0]])) for n in names if max(map(level, got[n, w] + got[n, ways[0]])) < 99]
        if len(d) > 1: print(f"{w}: {st.mean(d):+.3f} +- {st.stdev(d) / math.sqrt(len(d)):.3f}, lighter {sum(x < -.01 for x in d)}, heavier {sum(x > .01 for x in d)}; time {st.mean(st.median(r['seconds'] for r in got[n, w]) / st.median(r['seconds'] for r in got[n, ways[0]]) for n in names):.2f} times; nothing found {sum(level(r) == 99 for n in names for r in got[n, w])}")
