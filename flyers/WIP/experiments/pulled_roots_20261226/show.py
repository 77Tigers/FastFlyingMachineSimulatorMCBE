"""The lightest flyers of logs, counted in blocks that are too many for a push limit: show.py PL NUMBER LOG.."""
import os, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
pl = int(sys.argv[1]); over = lambda r: sum(max(0, l - pl) for l in r['loads']); rows = [(over(r), max(r['loads']), log, r) for log in sys.argv[3:] for r in screen.rows_of(log) if r['loads']]
for o, most, log, r in sorted(rows, key=lambda x: x[:2])[:int(sys.argv[2])]: print(f'{o} too many for {pl}, PL{most}, {len(r["loads"])} segments:', *sorted(r['loads'], reverse=True), os.path.join(os.path.dirname(log), 'long' if 'long' in log else 'flyers', r['flyer'] or ''))
