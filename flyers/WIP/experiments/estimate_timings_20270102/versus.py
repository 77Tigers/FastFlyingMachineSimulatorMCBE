"""Is estimate B better than A, or is that chance? versus.py EXE_A EXE_B LOG.. [--held]   Draws the graphs again and again (bootstrap): the part of the possible gain of best-of-8 and the rank correlation, B minus A, with the range that 80% of the draws are in."""
import collections, os, random, statistics as st, sys
import judge
def part(rows, rng, draws=400):
    got = top = any_ = 0
    for _ in range(draws): s = rng.sample(rows, 8); got += min(s)[1]; top += min(x[1] for x in s); any_ += st.fmean(x[1] for x in s)
    return 100 * (any_ - got) / (any_ - top)
if __name__ == '__main__':
    held = '--held' in sys.argv; args = [a for a in sys.argv[1:] if a != '--held']; rows = list(judge.read(args[2:], held)); said = [None if e == '-' else judge.said(os.path.abspath(e), rows) for e in args[:2]]
    by = collections.defaultdict(list)
    for r, y in rows:
        e = [r['burden'] if s is None else judge.burden(s[r['text']]) for s in said]
        if None not in e: by[r['name']].append((*e, y))
    all_ = []
    for name, l in sorted(by.items()):
        if len(l) < 12: continue
        rng = random.Random(3); d, c = [], []
        for _ in range(60):
            s = rng.choices(l, k=len(l)); k = rng.random(); x, y = ([(z[i], z[2]) for z in s] for i in (0, 1)); d.append(part(y, random.Random(k)) - part(x, random.Random(k)))
            c.append(st.correlation(judge.ranks([z[1] for z in s]), judge.ranks([z[2] for z in s])) - st.correlation(judge.ranks([z[0] for z in s]), judge.ranks([z[2] for z in s])))
        all_.append((d, c)); d, c = sorted(d), sorted(c); print(f'{name:10} {len(l):4}  part {st.mean(d):+4.0f}% ({d[6]:+.0f} to {d[53]:+.0f})   order {st.mean(c):+.2f} ({c[6]:+.2f} to {c[53]:+.2f})')
    d, c = (sorted(st.fmean(x[k][i] for x in all_) for i in range(60)) for k in (0, 1)); print(f'all             part {st.mean(d):+4.0f}% ({d[6]:+.0f} to {d[53]:+.0f})   order {st.mean(c):+.3f} ({c[6]:+.3f} to {c[53]:+.3f})')
