"""8b: are long flyers lighter? Length: from the last to the first segment along the flight (middles of their glue); width: the same across. One number per start (basin.py), before and after."""
import sys; from basin import *
from scipy import stats
size = lambda sh: (np.ptp(np.array(sh['middle'])[:, 2]), np.hypot(*np.ptp(np.array(sh['middle'])[:, :2], axis=0)))
if __name__ == '__main__':
    for g in sys.argv[1:]:
        r = [x for x in rows('basin') if x['key'][0] == g and 'end' in x]; ids = sorted({x['key'][1] for x in r}); mean = lambda f: np.array([np.mean([f(x) for x in r if x['key'][1] == s]) for s in ids])
        a, b, w = mean(lambda x: size(x['first'])[0]), mean(lambda x: size(x['shape'])[0]), mean(lambda x: weight(x['end'])); t = lambda x, y: '{:+.2f} (chance {:.3f})'.format(*stats.spearmanr(x, y))
        print(f'{g:8} {len(ids)} starts: length {a.min():.0f} to {a.max():.0f} before, {b.min():.0f} to {b.max():.0f} after; before with after {t(a, b)}, length after with weight {t(b, w)}, length before with weight {t(a, w)}; width after with weight {t(mean(lambda x: size(x["shape"])[1]), w)}')
