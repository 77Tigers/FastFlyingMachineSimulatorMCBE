"""How good could an estimate be at best? ceiling.py LOG AGAIN_LOG   Builds of the same graph with two seeds: the rank correlation r of the two. What knows the true weight of every graph would have about sqrt(r) with one build. Also the part of best-of-8 that one build would get, as an estimate of the other."""
import collections, json, math, random, statistics as st, sys
import judge, versus
first = {r['text']: y for r, y in [*judge.read([sys.argv[1]]), *judge.read([sys.argv[1]], True)]}; by = collections.defaultdict(list)
for held in (False, True):
    for r, y in judge.read([sys.argv[2]], held):
        if r['text'] in first: by[r['name']].append((first[r['text']], y))
all_ = []
for n, l in sorted(by.items()):
    if len(l) < 10: continue
    x, y = zip(*l); c = st.correlation(judge.ranks(x), judge.ranks(y)); d = st.median(abs(a - b) for a, b in l); all_.append((c, versus.part(l, random.Random(1)))); print(f'{n:10} {len(l):3}  two seeds {c:+.2f}, so at best {math.sqrt(max(c, 0)):.2f}; differ by {d:.2f} (half of them); one build as estimate: part {all_[-1][1]:.0f}%')
print(f'all: at best {st.mean(math.sqrt(max(c, 0)) for c, _ in all_):.2f}, one build as estimate: part {st.mean(p for _, p in all_):.0f}%')
