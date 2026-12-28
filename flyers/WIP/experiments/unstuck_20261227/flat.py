"""1: flat region or stuck? Flyers go on without heat (and with a steady one): how many changes are free, how far do they drift, do they get lighter?   flat.py STEPS HEAT.."""
import sys; from lab import *
if __name__ == '__main__':
    steps, heats = int(sys.argv[1]), sys.argv[2:]
    for g in GRAPHS:
        got = run('flat', [([g, s, h, steps], g, flyer(g, s), ['--phases', f'{steps}:{h}:{h}', '--growth', '1.6,1.6', '--every', steps // 20, '--seed', s]) for h in heats for s in starts(g)])
        for h in heats:
            r = [x for x in got if x['key'][2] == h and x['key'][0] == g and 'begin' in x]; did = np.array([np.sum([v for v in x['did'].values()], axis=0) for x in r], float)
            far = np.array([[np.linalg.norm(moved(x['shapes'][0], t['shape']), axis=1).mean() for t in x['trace']] for x in r]); far = far[:, [1, 2, 4, 9, 19]].mean(0)
            w = np.array([[weight(t['loads']) for t in x['trace']] for x in r]); w = (w - w[:, :1])[:, [1, 2, 4, 9, 19]]
            print(f'{g:4} heat {h:>5}: of 100 changes tried {100 * (did[:, 1] / did[:, 0]).mean():5.1f} taken, {100 * (did[:, 2] / did[:, 0]).mean():5.1f} free, {100 * (did[:, 3] / did[:, 0]).mean():4.1f} lighter | mean blocks gone', *(f'{v:.2f}' for v in far), '| weight', *(f'{v:+.2f}' for v in w.mean(0)), f'+- {w[:, -1].std() / len(r) ** .5:.2f}')
