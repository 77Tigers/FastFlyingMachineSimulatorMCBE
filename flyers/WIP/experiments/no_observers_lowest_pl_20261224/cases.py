"""How far flyers get in the 80 standard cases, in 10,000 ticks: cases.py FLYER .."""
import collections, os, sys, tempfile; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4)))
from pathlib import Path
from fastflyer import research
for p in sys.argv[1:]:
    with tempfile.TemporaryDirectory() as tmp: rows = research.samples(Path(p).resolve(), None, None, Path(tmp) / 's.csv', 10000, distance=1, exact=False)
    d = sorted(r['distance'] for r in rows); print(p, len(rows), 'cases, distance', d[0], 'to', d[-1], 'mean', sum(d) / len(d), dict(collections.Counter(d).most_common(4)), 'pass', sum(r['pass'] is True for r in rows)); print('  one row:', rows[0])
