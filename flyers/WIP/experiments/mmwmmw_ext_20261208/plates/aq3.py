"""Symmetric AQ (Unit A + hopper-driven second plate Q = M2), search pipeline of d6j2 in D6MODE=aq.
   python aq3.py cand M x0 x1 | combos"""
import os, sys, time, pickle, itertools
os.environ.setdefault('D6MODE', 'aq')
from d6s import *
from d6joint2 import joint, COST
PK = os.environ.get('AQPK', 'aq3.pkl')
FQ = [('Q', 0), ('T4', 0)]
SPEC = {'A0s': (True, 0, 'Q', FQ), 'A0p': (False, 0, 'Q', FQ), 'A5s': (True, 5, 'Q', [('P', 1)])}
YZ = ((-3, 3), (-1, 5))
def load(): return pickle.load(open(PK, 'rb')) if os.path.exists(PK) else {'cand': {}}
if __name__ == '__main__':
    db = load(); T = time.time()
    if sys.argv[1] == 'cand':
        m, x0, x1 = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); st, f, v, pwb = SPEC[m]
        r = scan4([], m, st, f, v, pwb, ((x0, x1),) + YZ, cap=4.6)
        db['cand'][m] = sorted(set(db['cand'].get(m, [])) | {(s, (m, st, f, p, v, pw)) for s, p, pw in r})
        print(m, len(r), len(db['cand'][m]), db['cand'][m][:2])
    elif sys.argv[1] == 'combos':
        a, b = sys.argv[2], sys.argv[3]; out = []; k = int(sys.argv[4]) if len(sys.argv) > 4 else 12
        for (sa, ma), (sb, mb) in itertools.product(db['cand'][a][:k], db['cand'][b][:k]):
            if time.time() - T > 4.3: print('cap'); break
            try: A = build([ma, mb])
            except ValueError: continue
            if errs(A.d): continue
            ok, res = joint([ma, mb], budget=0.5)
            if ok: out.append((COST[0] + sa + sb, ma, mb))
        out.sort(); print(len(out)); [print(o) for o in out[:6]]
        db.setdefault('good', []); db['good'] = sorted(set(db['good']) | set(out))
    pickle.dump(db, open(PK, 'wb'))
