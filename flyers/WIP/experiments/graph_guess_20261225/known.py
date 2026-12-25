"""What does the guess say about the best flyers of the bank, whose graphs it has not seen? And what do they weigh after 5,000 steps?"""
import glob, os, pickle, numpy as np, hunt, bank, feats as F, sys
G = pickle.load(open(hunt.OUT + '/model.pkl', 'rb')); got = []
for f in sorted(glob.glob(hunt.root + '/flyers/bank/pl1[5-7]/*.flyer')):
    w, a, l = bank.graph(f)
    if any(x not in F.NAMES for x in w) or len(w) > 14 or not l or any(s >= len(w) for _, _, s, _ in a) or sum(x[3] for x in a) != 4 * len(w): continue
    f_ = F.feats(w, a)
    if f_ is None: print('no feats', f); continue
    got.append((os.path.basename(f)[:-6], w, a, l, f_))
for (n, w, a, l, _), p in zip(got, G.loads([g[4] for g in got])):
    b = hunt.build(w, a, 5000); q = np.log(hunt.cost(p)); print(f'{n:36} {len(w):2} segments, guess {p.mean():.2f} cost {q.mean():.2f} +- {q.std():.2f} | 5000 steps {np.mean(b) if b else 0:.2f} | the flyer {np.mean(l):.2f}', flush=True)
