"""1: a global fault made by hand. Half of a finished flyer goes 2 blocks away and is repaired there; does the usual search get rid of that, and what does it take?   plant.py STEPS HEAT..
Beside it the same flyers without a fault, with the same steps, and cold flyers in which the cut joints were only made anew (0 blocks)."""
import sys, random; import lab; from lab import *; import groups
lab.EXE = EXE.replace('gc-lab.exe', 'gc-lab3.exe')
if __name__ == '__main__':
    steps, heats = int(sys.argv[1]), sys.argv[2:]
    for g in GRAPHS:
        n = arrows(g)[1]; big = [x for x in groups.chance(g, 5) + groups.springs(g) if len(x) >= n // 3]; jobs = []
        for s in starts(g):
            pick = random.Random(s); group, axis, way = '-'.join(map(str, pick.choice(big))), pick.randrange(3), pick.choice((-1, 1))
            for h in heats:
                for name, by in (('none', None), ('joints', 0), ('fault', 2 * way)):
                    jobs.append(([g, s, h, name, steps], g, f'{OUT}/stuck/{g}_{s}.flyer', ['--phases', f'1500:0:0 {steps}:{h}:0', '--growth', '1.6,1.6', '--every', 1500, '--seed', s, '--repair', 8] + ([] if by is None else ['--plant', f'{group}:{axis}:{by}'])))
        def slim(r): t = r['trace']; return dict(begin=r['begin'], planted=t[0]['loads'], cold=t[1]['loads'], end=r['end'], best=r['best'], shapes=r['shapes'], coldshape=t[1]['shape'])
        got = {tuple(r['key'][1:4]): r for r in run('plant', jobs, slim=slim) if 'begin' in r}; group = {j[0][1]: list(map(int, j[3][-1].split(':')[0].split('-'))) for j in jobs if '--plant' in j[3]}; axis = {j[0][1]: int(j[3][-1].split(':')[1]) for j in jobs if '--plant' in j[3]}
        for h in heats:
            ids = [s for s in starts(g) if all((s, h, k) in got for k in ('none', 'joints', 'fault'))]; print(f'{g:4} heat {h}: {len(ids)} of {len(starts(g))} flyers', end='')
            def off(s, k, which): r = got[s, h, k]; m = lambda x: np.array(x['middle']); i = np.isin(np.arange(n), group[s]); a, b = m(r['shapes'][0]), m(r[which] if which == 'coldshape' else r['shapes'][2]); return abs((b[i, axis[s]].mean() - b[~i, axis[s]].mean()) - (a[i, axis[s]].mean() - a[~i, axis[s]].mean()))
            for k in ('none', 'joints', 'fault'):
                c, e = (err([weight(got[s, h, k][w]) - weight(got[s, h, k]['begin']) for s in ids]) for w in ('cold', 'end')); print(f' | {k}: cold {c[0]:+.2f} +- {c[1]:.2f}, end {e[0]:+.2f} +- {e[1]:.2f}, still off {np.median([off(s, k, "coldshape") for s in ids]):.1f} -> {np.median([off(s, k, "end") for s in ids]):.1f}', end='')
            print()
