"""Writes the graph of every flyer in logs of hood.py in the numbering of the builder: own.py LOG..   Reading it from the flyers takes 0.25 s each, so hood.py should find it in the log. Keeps what it has if it is stopped (SECONDS=150)."""
import json, sys, os, time, bank
from concurrent.futures import ThreadPoolExecutor
end = time.time() + float(os.environ.get('SECONDS', 150)); known = {}; logs = {f: [json.loads(x) for x in open(f)] for f in sys.argv[1:]}
for R in logs.values(): known |= {r['file']: (r['w'], r['a']) for r in R if r.get('own')}
def do(f):
    if f not in known and time.time() < end: known[f] = bank.graph(f)[:2]
with ThreadPoolExecutor(6) as ex: list(ex.map(do, {r['file'] for R in logs.values() for r in R}))
for f, R in logs.items():
    for r in R:
        if r['file'] in known: r['w'], r['a'] = known[r['file']]; r['own'] = True
    R = [r for r in R if not r.get('own') or len(r['w']) == len(r['loads'])]; open(f, 'w').write(''.join(json.dumps(r) + '\n' for r in R)); print(f, len(R), 'not read yet', sum(not r.get('own') for r in R))
