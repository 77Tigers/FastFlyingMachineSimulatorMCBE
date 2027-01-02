"""Is there more in the features than the burden uses? trees.py EXE LOG..   Extra trees on totals, highest values and softly added up loads of all features, trained on all timings but one (levels compared with the middle of their timing). Only to see what is there: no tool uses this."""
import collections, os, sys
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
import learn, judge
D = learn.load(os.path.abspath(sys.argv[1]), sys.argv[2:]); keys = ['d_pow', 'd_red', 'torn']; there = D['load'] > -50; base = learn.value(learn.fit(D, keys), keys, D); X = {'burden': base, 'size': there.sum(1)}
top = np.sort(D['load'], 1)[:, ::-1]; X['max'] = top[:, 0]; X['second'] = top[:, 1]; X['third'] = top[:, 2]; w = 1.9 ** (D['load'] - top[:, :1]); w /= w.sum(1)[:, None]
for k in D:
    if k[:2] == 'f_': X['all ' + k[2:]] = D[k].sum(1); X['most ' + k[2:]] = np.where(there, D[k], -9).max(1); X['heavy ' + k[2:]] = (w * D[k]).sum(1)
def centre(v): out = v.astype(float).copy(); [out.__setitem__(D['name'] == t, v[D['name'] == t] - np.median(v[D['name'] == t])) for t in np.unique(D['name'])]; return out
names = list(X); A = np.stack([centre(X[k]) for k in names], 1); y = centre(D['y']); scale = np.array([max(.5, y[D['name'] == t].std()) for t in D['name']]); rows = {}; weight = np.zeros(len(names))
for only in (None, 'b'):
    for t in np.unique(D['name']):
        at = D['name'] != t; m = ExtraTreesRegressor(400, min_samples_leaf=4, max_features=.4, n_jobs=3, random_state=1).fit(A[at], (y - centre(base))[at] if only else y[at], 1 / scale[at]); weight += m.feature_importances_; rows[t] = list(zip(m.predict(A[~at]) + (centre(base)[~at] if only else 0), D['y'][~at]))
    got = judge.table(rows, 'on burden' if only else 'alone')
print(', '.join(f'{names[i]} {weight[i]:.2f}' for i in np.argsort(-weight)[:30]))
