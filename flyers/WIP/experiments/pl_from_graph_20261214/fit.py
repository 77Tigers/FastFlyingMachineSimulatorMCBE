"""Fit and test tools/graph_pl.py on target/pl_facts.json (made by gather.mjs).  python fit.py  (about 2 min)
The law: offsets of all arrows. The test: predict the PL of every flyer family from the other families."""
import json, os, re, sys, time
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '../../../../tools'))
from old_model import lengths, FLAT, LONG, BLOCK
FAM = [('nk_', 'N_k rings'), ('n3_five|n4_twelve|n6_|four_push|four_seg|five_seg', 'push rings'), ('crossf|crossl|lightning|material|shared_red|upright\\.', 'two bodies 2.5'),
       ('mixed_screw|twin_screw', 'mixed screws'), ('exclusive|human_tm|human_3bps|human_orig|mmwmw|human_hopping_chain', '3 bps chains'),
       ('compact|upright_pair', 'pairs 1.67'), ('ring26', '40/13 ring'), ('tm_7|mirrored|opus|rigid_chain', '2.5 chains')]
fam = lambda s: next((v for k, v in FAM if re.match(k, s.split('/')[1])), s.split('/')[1])
F = []
broken = total = 0
for f in json.load(open(H + '/../../../../target/pl_facts.json')):
    n, mv = f['nodes'], [q['moves'] for q in f['nodes']]
    if len(n) < 2 or not f['edges'] or np.ptp(mv) > 1e-6: continue
    m, c = mv[0], f['cycle']
    for e in f['edges']:
        if e['src'] == e['dst']: continue
        a, b = n[e['src']], n[e['dst']]; d = (1 + 4 * m / c) * (1 if e['kind'] == 'push' else -1)
        total += 1; broken += not b['lo'][0] - a['hi'][0] - .01 <= d <= b['hi'][0] - a['lo'][0] + .01
    f.update(m=m, fam=fam(f['file']), arrows=[(e['src'], e['dst'], 1 if e['kind'] == 'push' else -1, e['moves']) for e in f['edges']],
             real=max(q['load'] for q in n), rest=max(len(r) for q in n for r in re.findall(r'\.+', (q['word'] * 2))), L=np.mean([q['hi'][0] - q['lo'][0] + 1 for q in n]))
    F.append(f)
print(f'offset law 1+2u: {total - broken} of {total} arrows')
G = [f for f in F if f['rest'] >= 5]  # an m is one tick long and a slot is two: two resting slots = 5 dots
print(len(F), 'steady flyers,', len(G), 'with two resting slots in a row; others:', sorted({f['file'] for f in F if f not in G}))
G = [f for f in G if f['pl'] <= 50]
best = {}
for f in G:
    n = len(f['nodes'])  # same graph up to renaming (degrees compared, enough here)
    deg = sorted((sorted((sg, k, ) for s, t, sg, k in f['arrows'] if t == i), sorted((sg, k) for s, t, sg, k in f['arrows'] if s == i)) for i in range(n))
    k = (f['m'], f['cycle'], str(deg))
    if k not in best or f['real'] < best[k]['real']: best[k] = f
B = list(best.values()); print(len(G), 'up to PL50,', len(B), 'best of their graph')
def fit(T):
    w = np.array([2, 1, 1.])
    for it in range(4):
        X, y, k = [], [], []
        for f in T:
            r = lengths(len(f['nodes']), f['arrows'], f['m'], f['cycle'], w, 1.0)
            for j in np.flatnonzero(r['load'] >= r['load'].max() - .01):
                q = np.mean(r['load'] >= r['load'].max() - .01) * len(r['load'])
                X.append([f['m'], f['m'] * (r['length'][j] > 1), r['length'][j] - 1]); y.append(f['real'] - r['pistons'][j]); k.append(1 / f['real'] / np.sqrt(q))
        X, y, k = np.array(X, float), np.array(y), np.array(k)
        R = .15 * np.eye(3)  # weak pull towards the start values
        w = .5 * w + .5 * np.linalg.lstsq(np.vstack([X * k[:, None], R]), np.r_[y * k, R @ [2, 1, 1]], rcond=None)[0]
        w = np.maximum(w, .05)
    return w
t = time.time(); w = fit(B); print('weights FLAT LONG BLOCK', w.round(2), f'{time.time() - t:.0f} s')
print('best case (unfitted weights) and fitted, against the best flyer of every graph:')
d = []
for f in sorted(B, key=lambda f: (f['m'] / f['cycle'], f['real'])):
    a, b = (lengths(len(f['nodes']), f['arrows'], f['m'], f['cycle'], x, 3.0)['pl'] for x in ((FLAT, LONG, BLOCK), w))
    d.append(f['real'] - a); print(f"  {10 * f['m'] / f['cycle']:.2f} bps N{len(f['nodes']):3} {f['file'][:44]:44} real {f['real']:3}  best case {a:3.0f}  typical {b:5.1f}")
d = np.array(d); print(f'real minus best case: median {np.median(d):.0f}, lowest {d.min():.0f}, within 0-3: {np.mean((d >= 0) & (d <= 3)):.0%}')
rows = []
for k in sorted({f['fam'] for f in G}):
    v = fit([f for f in B if f['fam'] != k])
    for f in G:
        if f['fam'] != k: continue
        r = lengths(len(f['nodes']), f['arrows'], f['m'], f['cycle'], v, 2.0); s = lengths(len(f['nodes']), f['arrows'], f['m'], f['cycle'], w, 2.0)
        rows.append((k, f['file'], f['real'], r['pl'], s['pl'], r['length'].mean(), f['L'], f in B))
for nm, S in (('all', rows), ('best of their graph', [r for r in rows if r[-1]])):
    e = np.array([abs(r[3] / r[2] - 1) for r in S]); e2 = np.array([abs(r[4] / r[2] - 1) for r in S]); a = np.array([abs(r[3] - r[2]) for r in S])
    print(f'{nm}: {len(S)} flyers, unseen family error median {np.median(e):.0%}, 75th {np.percentile(e, 75):.0%}, worst {e.max():.0%}, median {np.median(a):.1f} blocks; with all families in the fit {np.median(e2):.0%}')
for r in rows: print(f"{'*' if r[-1] else ' '} {r[0]:16} {r[1][:44]:44} real {r[2]:3} unseen {r[3]:5.1f} fitted {r[4]:5.1f}   mean length {r[6]:.1f}, predicted {r[5]:.1f}")
