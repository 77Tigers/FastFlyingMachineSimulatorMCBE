"""Which graphs of the bank are in the logs? bank.py [FLYER..]"""
import sys, glob, re, subprocess, json, hunt, data, os
import feats as F
def graph(f):
    t = subprocess.run([hunt.exe, 'timing', f], capture_output=True, text=True).stdout; m = re.search(r'loads \[(.*?)\]', t)
    return re.findall(r'^word (\d+)', t, re.M), [(int(v), k, int(s), int(c)) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', t, re.M)], list(map(int, m[1].split(', '))) if m else None
canon = lambda ws: min(tuple(sorted(F.turned(w, k) for w in ws)) for k in range(0, 12, 2))
if __name__ == '__main__':
    old = [r for r in data.load([data.OLD], bank=False)[0]]; new = [json.loads(l) for l in open(hunt.LOG)]; O = {hunt.name(r['words'], r['arrows']) for r in old}; N = {}
    for i, r in enumerate(new): N.setdefault(hunt.name(r['words'], r['arrows']), i)
    from collections import Counter
    W, V = Counter(canon(r['words']) for r in old), Counter(canon(r['words']) for r in new)
    for f in sys.argv[1:] or sorted(glob.glob(hunt.root + '/flyers/bank/pl1[5-7]/*.flyer')):
        w, a, l = graph(f)
        if any(x not in F.NAMES for x in w) or len(w) > 14 or not l or any(s >= len(w) for _, _, s, _ in a) or sum(x[3] for x in a) != 4 * len(w): continue
        k = hunt.name(w, a); print(f'{os.path.basename(f)[:-6]:36} {len(w)} segments, {sum(max(0, x - 14) for x in l)} too many | old log: graph {k in O}, its timings {W[canon(w)]} | written by the guess: {N.get(k, "no")}, its timings {V[canon(w)]}')
