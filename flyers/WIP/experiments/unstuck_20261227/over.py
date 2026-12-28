"""9c: only the PL counts. From finished flyers (stuck.py state): in how many does the PL fall within STEPS placements, with the usual price of a block and when only blocks above the next PL count?   over.py STEPS SEEDS"""
import sys; import lab, sched; from sched import *
lab.EXE = lab.EXE.replace('gc-lab4.exe', 'gc-lab13.exe'); WAYS = [('usual', '0.05'), ('usual', '0.1'), ('usual', '0.2'), ('usual aim', '0.1'), ('over', '0.02'), ('over', '0.05'), ('over', '0.1'), ('over aim', '0.05')]
if __name__ == '__main__':
    steps, seeds = map(int, sys.argv[1:3])
    got = run('over', [([g, s, k, *w, steps], g, f'{OUT}/stuck/{g}_{s}.flyer', ['--phases', f'{steps}:{w[1]}:0', '--growth', '1.6,1.6', '--seed', 100 * k + s] + (['--over'] if 'over' in w[0] else []) + (['--aim'] if 'aim' in w[0] else [])) for k in range(seeds) for s in range(1, 25) for w in WAYS for g in ('core', 'n3', 'n4') if os.path.exists(f'{OUT}/stuck/{g}_{s}.flyer')], slim=lambda r: dict(begin=r['begin'], end=r['end'], best=r['best']))
    for w in WAYS:
        line = f'{w[0]:10} heat {w[1]:>4}'
        for g in ('core', 'n3', 'n4'):
            r = [x for x in got if 'best' in x and x['key'][0] == g and x['key'][3:5] == list(w)]; f = per_start([(x['key'][1], max(x['best']) - max(x['begin'])) for x in r]); q = per_start([(x['key'][1], level(x['best']) - level(x['begin'])) for x in r]); line += f' | {g}: PL {f[0]:+.2f} +- {f[1]:.2f}, level {q[0]:+.2f} +- {q[1]:.2f}, fell in {np.mean([max(x["best"]) < max(x["begin"]) for x in r]):.0%}'
        print(line, flush=True)
