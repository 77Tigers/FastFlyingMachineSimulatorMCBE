"""2: which cooling is best with equal placements? Every flyer is first scrambled (1,500 placements at heat 0.6), so nobody profits from a good start.   sched.py BUDGET FLYERS [GRAPH..]
straight: from that heat to 0. log: as much time for every halving. rule: the heat follows by itself, so that the flyer stays so much heavier (in weight) than its lightest so far, down to 0. four: four builds with a quarter each, the lightest counts.
core, n3 and n4 are the graphs that I looked at; the other four were not looked at before the schedules were chosen."""
import sys; import lab; from lab import *
lab.EXE = EXE = lab.EXE.replace('gc-lab.exe', 'gc-lab4.exe')
NEW = dict(loop5='loop5.t', n2='n2_7.t', machine='machine.t', n5='n5.t')
for g, t in NEW.items(): GRAPHS[g] = (t, 'x', 24)
def begin(g, s): return f'{OUT}/scrambled/{g}_{s}.flyer'
def first(g, s):
    if os.path.exists(begin(g, s)): return
    os.makedirs(f'{OUT}/scrambled', exist_ok=True); raw = f'{OUT}/scrambled/{g}_{s}_raw.flyer' if g in NEW else flyer(g, s)
    if g in NEW: subprocess.run([EXE, 'build', '--timing', timing(g), '--builders', '1', '--steps', '4000', '--seed', str(s), '-o', raw], capture_output=True)
    if os.path.exists(raw): subprocess.run([EXE, 'lab', timing(g), raw, '--phases', '1500:0.6:0.6', '--growth', '1.6,1.6', '--seed', str(s), '--last', begin(g, s)], capture_output=True)
def phases(name, budget, n):
    kind, *x = name.split(' '); x = [float(v) if v != '2/n' else 2 / n for v in x]
    if kind == 'straight': return f'{budget}:{x[0]:.4f}:0'
    if kind == 'log': h = np.geomspace(.5, .005, 9); return ' '.join(f'{budget // 8}:{a:.4f}:{b:.4f}' for a, b in zip(h, h[1:]))
    if kind == 'rule': return f'{budget}:~{x[0]}:0'
NAMES = ['straight 0.5', 'straight 0.2', 'straight 0.1', 'straight 0.05', 'straight 2/n', 'log', 'rule 0.05', 'rule 0.1', 'rule 0.2', 'rule 0.4', 'rule 0.8']
def show(budget, graphs, flyers):
    all_ = [r for r in rows('sched') if r['key'][3] == budget and 'best' in r]; print(f'budget {budget}: level (PL - 1 / heaviest) of the lightest flyer, below the mean of all schedules; weight behind it'); total = {}
    for name in NAMES:
        line = f'{name:14}'
        for g in graphs:
            r = {x['key'][1]: x for x in all_ if x['key'][0] == g and x['key'][2] == name}
            ids = [s for s in r if all(any(x['key'][:3] == [g, s, m] for x in all_) for m in NAMES)] if False else list(r); base = [np.mean([f(x['best']) for x in all_ if x['key'][0] == g]) for f in (level, weight)]
            d = [level(r[s]['best']) - base[0] for s in ids]; w = [weight(r[s]['best']) - base[1] for s in ids]; total.setdefault(name, []).append((np.mean(d), np.mean(w))); line += f' | {np.mean(d):+.2f} {np.mean(w):+.2f} ({np.std(w) / len(w) ** .5:.2f})'
        m = np.mean(total[name], axis=0); print(line + f' || all graphs {m[0]:+.3f} {m[1]:+.3f}')
if __name__ == '__main__':
    budget, flyers, graphs = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:] or list(GRAPHS); ids = range(1, flyers + 1)
    with ThreadPoolExecutor(14) as pool: list(pool.map(lambda j: first(*j), [(g, s) for g in graphs for s in ids]))
    slim = lambda r: dict(begin=r['begin'], end=r['end'], best=r['best'], heats=[(t['step'], t['heat']) for t in r['trace']] )
    run('sched', [([g, s, name, budget], g, begin(g, s), ['--phases', phases(name, budget, arrows(g)[1]), '--growth', '1.6,1.6', '--seed', s, '--every', budget // 20]) for s in ids for name in NAMES for g in graphs if os.path.exists(begin(g, s))], slim=slim)
    print(' ' * 14, *graphs, sep=' | '); show(budget, graphs, flyers)
