"""6: finished chains of the builder (24 segments pushing each other, PL8 is possible at N3), the same number of placements spent in different ways.   zone.py PLACEMENTS SEEDS [NAME..]
hot H: heat H to 0 everywhere. tails: 30 of 1000 turns move everything from one segment to the front end by one block. pieces: the same with a piece in the middle. zone: only 4 neighbouring segments are hot, and that goes to the front (forward), to the back, or anywhere (random), 4 times over the chain."""
import sys, random; import lab, crystal; from lab import *
lab.EXE = EXE.replace('gc-lab.exe', 'gc-lab9.exe'); M = crystal.M; B, N, BEST = crystal.BACK, 24, {3: 8, 4: 10}[M]; T = crystal.T; START = [f'{OUT}/chains/n{M}_{s}.flyer' for s in range(1, 9)]; NAME = '' if M == 3 else str(M)
own = lambda loads: [l - 20 for l in loads[B:]]
def window(c): return ','.join('1' if B <= i and abs(i - B - c) <= 1.5 else '0.3' if B <= i and abs(i - B - c) <= 3 else '0' for i in range(B + N))
def options(name, steps, seed):
    kind, *x = name.split(' '); tails = ['-'.join(map(str, range(B + k, B + N))) for k in range(1, N)]; pieces = ['-'.join(map(str, range(B + k, B + m))) for k in range(1, N - 1) for m in range(k + 1, N)]
    chain = ','.join('0' if i < B else '1' for i in range(B + N))
    if kind == 'hot': return ['--phases', f'{steps}:{x[0]}:0:{chain}']
    if kind in ('tails', 'pieces', 'both'): return ['--phases', f'{steps}:{x[0]}:0:{chain}', '--shift', 30, '--groups', ','.join(dict(tails=tails, pieces=pieces, both=tails * 11 + pieces)[kind])]
    if kind == 'zone':
        places = [c for _ in range(4) for c in range(N)]
        if x[1] == 'back': places = places[::-1]
        if x[1] == 'random': random.Random(seed).shuffle(places)
        return ['--phases', ' '.join(f'{steps // len(places)}:{x[0]}:{x[0]}:{window(c)}' for c in places[:-1]) + f' {steps // len(places)}:0:0:{chain}']
def more(loads): return sum(max(0, l - BEST) for l in own(loads)[3:-1])
if __name__ == '__main__':
    steps, seeds, names = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
    slim = lambda r: dict(begin=r['begin'], end=r['end'], best=r['best'], did=r['did'], shape=r['shapes'][2], best_shape=r['shapes'][1])
    got = run('zone' + NAME, [([name, s, k, steps], T, f, options(name, steps, k) + ['--growth', '1.6,1.6', '--seed', 100 * k + s]) for name in names for k in range(seeds) for s, f in enumerate(START)], slim=slim)
    f = [r for r in got if 'begin' in r]; print(f'at the start: {np.mean([more(r["begin"]) for r in f]):.1f} blocks above 8 in 20 segments (without the first 3 and the last), {np.mean([sum(l <= 8 for l in own(r["begin"])[3:-1]) for r in f]):.1f} at 8, PL {np.mean([max(own(r["begin"])[3:-1]) for r in f]):.1f}')
    for name in names:
        r = [x for x in f if x['key'][0] == name and x['key'][3] == steps]; m = per_start([(x['key'][1], more(x['end']) - more(x['begin'])) for x in r]); d = np.sum([x['did'].get('shift', [0] * 5) for x in r], axis=0)
        print(f'{name:22} blocks above 8: {np.mean([more(x["end"]) for x in r]):5.1f} (change {m[0]:+.1f} +- {m[1]:.1f}), at 8: {np.mean([sum(l <= 8 for l in own(x["end"])[3:-1]) for x in r]):4.1f}, PL {np.mean([max(own(x["end"])[3:-1]) for x in r]):.1f}, all at 8 in {sum(more(x["end"]) == 0 for x in r)} of {len(r)}' + (f' | shifts taken {d[1] / d[0]:.1%}, lighter {d[3] / d[0]:.1%}, {d[4] / (steps * len(r)):.0%} of the placements' if d[0] else ''))
