import json, os, collections
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); OLD = here + '/../five_directions_20261224/out/graphs_5000_steps.jsonl'
from feats import feats, NAMES, turned
def load(files, bank=True):
    """All graphs of the logs (bank: also those taken from flyers of the bank), equal ones (same numbering) put together with the mean of their loads."""
    out = {}
    for f in files:
        for l in open(f):
            if not l.strip(): continue
            r = json.loads(l)
            if any(w not in NAMES for w in r['words']) or not r.get('loads'): continue
            if not bank and not r['name'][0].isdigit(): continue
            steps = r.get('steps', 5000)
            a = [tuple(x) for x in r['arrows']]; k = json.dumps([r['words'], sorted(a), steps]); q = out.setdefault(k, dict(words=r['words'], arrows=a, runs=[], steps=steps, paper=r.get('paper'), src=os.path.basename(os.path.dirname(f)) or f)); q['runs'].append(r['loads'])
    rows = []
    for q in out.values():
        q['loads'] = np.mean(q['runs'], 0).astype(np.float32); q['f'] = feats(q['words'], q['arrows'], q['steps'])
        if q['f'] is not None: rows.append(q)
    return rows, len(out) - len(rows)
def climbs(files):
    """The builds of climbs, that go on from a flyer."""
    from feats import change_of
    out = []
    for f in files:
        for l in open(f):
            r = json.loads(l)
            if not r.get('loads') or 'pw' not in r: continue
            a = [tuple(x) for x in r['arrows']]; x = feats(r['words'], a, r['steps'], change_of(r['words'], a, r['old'], r['pw'], [tuple(y) for y in r['pa']], r['parent']))
            if x is not None: out.append(dict(words=r['words'], arrows=a, runs=[r['loads']], loads=np.array(r['loads'], np.float32), f=x, src=os.path.basename(os.path.dirname(f)), steps=r['steps'], weight=4, parent=r['parent'], told=r.get('guess')))
    return out
if __name__ == '__main__':
    import time; t = time.time(); R, bad = load([OLD]); print(len(R), 'rows', bad, 'cannot', time.time() - t, 's')
