"""8d: is a basin a cause? In the core the chain 3-4-5-6 is moved 4 blocks by force (6 ways), then 16,000 placements from heat 0.1. Which kind of flyer is it afterwards, and does its weight go with the kind it is now or with the one it was?"""
import lab, basin; from basin import *
lab.EXE = EXE.replace('gc-lab4.exe', 'gc-lab12.exe').replace('gc-lab.exe', 'gc-lab12.exe')
if __name__ == '__main__':
    r = [x for x in rows('basin') if x['key'][0] == 'core' and 'end' in x]; f = np.array([far(x['shape']) for x in r]); L = np.array([np.ptp(np.array(x['shape']['middle'])[:, 2]) for x in r])
    D = np.sqrt(((f[:, None] - f[None]) ** 2).mean(-1)); i, j = np.unravel_index(D.argmax(), D.shape); one = D[:, i] < D[:, j]; long = one if L[one].mean() > L[~one].mean() else ~one; mid = (f[long].mean(0), f[~long].mean(0)); kind = lambda sh: 'long' if ((far(sh) - mid[0]) ** 2).mean() < ((far(sh) - mid[1]) ** 2).mean() else 'wide'
    got = run('hop', [([s, axis, by, k], 'core', flyer('core', s), ['--phases', '16000:0.1:0', '--growth', '1.6,1.6', '--seed', 10 * k + s, '--repair', 8] + (['--plant', f'3-4-5-6:{axis}:{by}'] if by else [])) for s in starts('core') for k in (1, 2) for axis, by in [(0, 0)] + [(a, b) for a in range(3) for b in (-4, 4)]], slim=lambda r: dict(begin=r['begin'], end=r['end'], first=r['shapes'][0], shape=r['shapes'][2]))
    ok = [x for x in got if 'end' in x]; print(len(ok), 'of', len(got), 'fit'); base = {}; [base.setdefault(x['key'][0], []).append(weight(x['end'])) for x in ok if not x['key'][2]]
    for was in ('long', 'wide'):
        for now in ('long', 'wide'):
            for moved_ in (0, 1):
                q = [x for x in ok if kind(x['first']) == was and kind(x['shape']) == now and bool(x['key'][2]) == bool(moved_)]
                if q: d = per_start([(x['key'][0], weight(x['end'])) for x in q]); e = per_start([(x['key'][0], weight(x['end']) - np.mean(base[x['key'][0]])) for x in q]) if moved_ else (0, 0); print(f'was {was}, {"moved by force" if moved_ else "not moved":15}, is {now}: {len(q):3} tries of {len({x["key"][0] for x in q}):2} flyers, weight {d[0]:.2f} +- {d[1]:.2f}, against the same flyers not moved {e[0]:+.2f} +- {e[1]:.2f}')
