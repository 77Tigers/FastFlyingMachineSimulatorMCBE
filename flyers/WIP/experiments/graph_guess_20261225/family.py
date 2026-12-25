"""The family of a graph: its loops of pushes (segments that push each other around), as timings with the pushes inside and the pulls that they get. family.py lists those of the bank and of all logs with the lightest of each."""
import sys, glob, json, collections, os
import feats as F
def loops(words, arrows):
    n = len(words); go = collections.defaultdict(set)
    for v, k, s, c in arrows:
        if k == 'push': go[s].add(v)
    def reach(x):
        seen, todo = set(), [x]
        while todo:
            for y in go[todo.pop()] - seen: seen.add(y); todo.append(y)
        return seen
    R = [reach(x) for x in range(n)]; out = []; done = set()
    for x in range(n):
        if x in R[x] and x not in done: L = sorted(y for y in R[x] if x in R[y]); done |= set(L); out.append(L)
    return out
def family(words, arrows):
    """Loops of pushes; none: a loop that needs pulls."""
    out = []
    for L in loops(words, arrows):
        def tag(x, k): return F.NAMES[F.turned(words[x], k)], sum(c for v, q, s, c in arrows if v == x and q == 'push' and s in L), sum(c for v, q, s, c in arrows if v == x and q == 'pull')
        out.append(min(tuple(sorted(tag(x, k) for x in L)) for k in range(0, 12, 2)))
    return tuple(sorted(out))
def show(f): return ' + '.join(' '.join(f'{w}:{p}p{l}l' for w, p, l in L) for L in f) or 'no loop of pushes'
if __name__ == '__main__':
    import hunt, bank; best = {}; count = collections.Counter()
    def put(w, a, l, name): f = family(w, a); t = sum(max(0, x - 14) for x in l), len(l), name, list(map(int, l)); count[f] += 1; best[f] = min(best.get(f, t), t)
    for f in glob.glob(hunt.root + '/flyers/bank/pl1[56]/*.flyer'):
        w, a, l = bank.graph(f)
        if l and all(x in F.NAMES for x in w) and all(s < len(w) for _, _, s, _ in a): put(w, a, l, 'BANK ' + os.path.basename(f)[:-6])
    for g in glob.glob(hunt.here + '/out/*/log.jsonl'):
        for l in open(g):
            r = json.loads(l)
            if r.get('loads'): put(r['words'], [tuple(x) for x in r['arrows']], r['loads'], os.path.basename(os.path.dirname(g)))
    for f, t in sorted(best.items(), key=lambda x: x[1])[:int(sys.argv[1]) if sys.argv[1:] else 25]: print(t[0], t[1:], count[f], '|', show(f))
