"""7: which changes were needed when the PL fell? A finished flyer is heated until its PL is one lower; then everything that can goes back to where it was while the PL stays low.   needed.py TRIES SEEDS HEAT
The control may also keep the old PL: there everything should go back. Where it does not, the way back is too hard to say anything, and that try does not count."""
import sys; import lab; from lab import *
lab.EXE = EXE.replace('gc-lab.exe', 'gc-lab9.exe')
def groups_in(g, segments):
    """How many pieces do these segments make, joined by arrows?"""
    a, n = arrows(g); left = set(segments); count = 0
    while left:
        count += 1; piece = [left.pop()]
        while piece:
            s = piece.pop(); near = {v for v, q, _ in a if q == s} | {q for v, q, _ in a if v == s}; piece += list(near & left); left -= near
    return count
if __name__ == '__main__':
    tries, seeds, heat = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    for g in ('core', 'n3', 'n4'):
        got = run('needed', [([g, s, k, heat, tries], g, flyer(g, s), ['--needed', '--relax', tries, '--phases', f'20000:{heat}:0', '--seed', k]) for k in range(1, seeds + 1) for s in starts(g)])
        ok = [r for r in got if 'begin' in r]; good = [r for r in ok if not r['control']]
        print(f'{g:4} heat {heat}: PL fell in {len(ok)} of {len(got)}, way back found in {len(good)}', end='')
        if not good: print(); continue
        q = lambda v: f'{np.median(v):.0f} ({np.quantile(v, .1):.0f} to {np.quantile(v, .9):.0f})'; n = arrows(g)[1]; seg = [sorted(set(r['needed'])) for r in good]
        heavy = [np.mean([i in x for i in range(n) if r['begin'][i] == max(r['begin'])]) for r, x in zip(good, seg)]; rest = [np.mean([i in x for i in range(n) if r['begin'][i] < max(r['begin'])]) for r, x in zip(good, seg)]
        far = [np.linalg.norm(moved(r['shapes'][0], r['shapes'][1]), axis=1).max() for r in good]
        print(f' | pistons: {good[0]["pistons"]}, changed {q([len(r["other"]) for r in good])}, needed {q([len(r["needed"]) for r in good])} | segments of {n}: {q([len(x) for x in seg])}, in {np.mean([groups_in(g, x) for x in seg]):.1f} pieces | heaviest segments among them {np.mean(heavy):.0%}, others {np.mean(rest):.0%} | the segment that went furthest: {np.median(far):.1f} blocks ({np.quantile(far, .9):.1f}) | highest weight on the way {np.median([r["high"] - weight(r["begin"]) for r in good]):+.2f}')
