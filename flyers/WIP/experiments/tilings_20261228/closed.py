"""Which tiles could end? closed.py < tiles.jsonl (of `graph-construct tile --all`)
A piece of an endless flyer has segments at its rim that miss a copy that moves them. If the steps to the copies that move a segment add up to nothing (each at least once), going from
mover to mover can lead back, so every rim misses only some of them and there is something on the other side to take over. If they do not, everything hangs on one end: a chain.
Prints per (PL, pulls, how many movers, closed or a chain) how many there are and one of them. A place counts as (y, z, how far ahead on the average): x - moves * lag / cycle."""
import collections, json, sys
import numpy as np
from scipy.optimize import linprog
def movers(d):
    out = collections.OrderedDict()
    for p in d['pistons']:
        b = p['by']; out.setdefault((b['turn'], *b['to'], b['x'], b['lag']), []).append(p)
    return out
def closed(d):
    ms = list(movers(d))
    if any(k[0] for k in ms): return None
    v = np.array([[y, z, x - d['moves'] * lag / d['cycle']] for _, y, z, x, lag in ms]).T
    return linprog(np.ones(v.shape[1]), A_eq=v, b_eq=np.zeros(3), bounds=[(1, None)] * v.shape[1]).status == 0
if __name__ == '__main__':
    count, one, seen = collections.Counter(), {}, set()
    for line in sys.stdin:
        try: d = json.loads(line)
        except json.JSONDecodeError: continue
        same = json.dumps([d['cells'], [[p['pull'], p['at'], p['moves'], p['by']['turn'], p['by']['to'], p['by']['x'], p['by']['lag']] for p in d['pistons']]])
        if same in seen: continue
        seen.add(same); k = d['pl'], d['pulls'], len(movers(d)), {True: 'closed', False: 'chain', None: 'turned'}[closed(d)]; count[k] += 1; one.setdefault(k, line)
    for k in sorted(count): print(*k, count[k]); 
    for k in sorted(one):
        if k[3] != 'chain': print(k, one[k].strip()[:900])
