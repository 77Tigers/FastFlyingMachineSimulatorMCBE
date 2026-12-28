"""The strain of 27 December (Python, middles of segments 2.5 apart) beside that of the estimate (Rust, where the pistons act): old.py ASKED.jsonl. For strain.py as it was then: git show 12c8fe0e:flyers/WIP/experiments/whole_20261227/strain.py"""
import sys, os, numpy as np
import fit; from fit import R, X, Y, G, test
sys.path.append(os.path.abspath('../whole_20261227')); os.chdir('../whole_20261227'); from thin import graphs, EXE; from strain import strain, WISH
spaces = {}
for r, x in zip(R, X):
    w = r['words']; key = w[0].count('1'), len(w[0]); x['old'] = np.nan
    if key not in spaces:
        try: spaces[key] = graphs.Space(EXE, *key)
        except Exception as e: spaces[key] = None; print(key, type(e).__name__)
    S = spaces[key]; g = w, {(v, k, s): m for v, k, s, m in r['arrows']}
    if S and (i := S.inner(g)): t, per, _ = strain(S, *i, each=True); x['old'] = np.sqrt(t); x['oldseg'] = np.sqrt(per.max()); x['olda'] = np.sqrt(t / len(w))
ok = [i for i, x in enumerate(X) if x['old'] == x['old']]; print(len(ok), 'of', len(X), 'corr old/new', np.corrcoef([X[i]['old'] for i in ok], [X[i]['total'] for i in ok])[0, 1].round(3))
sets = [['level'], ['pair'], ['level', 'old', 'oldseg'], ['level', 'total', 'segment'], ['pair', 'old'], ['pair', 'total'], ['pair', 'old', 'oldseg'], ['pair', 'total', 'segment']]
last = [i for i in ok if 'whole_2026' in G[i][1]]; other = [i for i in ok if 'whole_2026' not in G[i][1] and 'lessons' not in G[i][1]]; les = [i for i in ok if 'lessons' in G[i][1]]
def rms(o): return round(float(np.sqrt(np.mean(np.concatenate(list(o.values())) ** 2))), 3)
for s in sets: print(f"{'+'.join(s):22}", 'of 27 Dec', rms(test(s, last, [G[i][1] for i in last], True)), ' other N4', rms(test(s, other, [G[i][1] for i in other], True)), ' six speeds, a constant each', rms(test(s, les, [G[i][0] for i in les], True)))
for q in sorted({G[i] for i in last}):
    k = [i for i in last if G[i] == q]; print(q, len(k), 'spread', Y[k].std().round(2), 'corr level', *[f"{n} {np.corrcoef([X[i][n] for i in k], Y[k])[0,1]:.2f}" for n in ('level', 'pair', 'old', 'total', 'size')])
