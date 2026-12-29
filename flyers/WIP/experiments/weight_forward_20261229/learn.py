"""Which steps make graphs lighter? learn.py LOG..: per kind of step how many builds, how the level changed, how often lighter."""
import collections, json, statistics as st, sys
by = collections.defaultdict(list)
for f in sys.argv[1:]:
    for r in map(json.loads, open(f)):
        if r['how'] == 'start' or r['level'] is None: continue
        h = r['how'].split(' x ', 1)[-1] if r['how'][0].isdigit() else r['how']; w = h.split(); n = w[1] if w[0][:-1] in ('to', 'beside', 'new') else ''
        kind = f"{w[0]} {'one move' if n == '1' else 'all moves' if n else ''} {'by ' + ('pull' if ' to a pull' in h or 'moved by a pull' in h else 'push') if ':' in h else ''}"
        by[kind + (' in all copies' if r['how'][0].isdigit() else '')].append((r['level'] - r['before'], r['before']))
for k, v in sorted(by.items(), key=lambda x: -len(x[1])): d = [a for a, _ in v]; print(f'{len(d):5} {k:44} change {st.mean(d):+.2f}  middle {st.median(d):+.2f}  lighter {100 * sum(x < -1e-9 for x in d) / len(d):3.0f}%   from below 17: {st.mean([a for a, b in v if b < 17] or [0]):+.2f} ({sum(b < 17 for _, b in v)})')
