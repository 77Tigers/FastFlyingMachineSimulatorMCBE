"""Joint module choice v2 (all 8 modules incl. hoppers; materials option 2).  Every run < 5 s.
  python d6j2.py cand M x0 x1     candidates of module M with x in [x0, x1] (appends)
  python d6j2.py pairs            pairwise compatibility (resumable)
  python d6j2.py pick             min-score compatible tuple, then full host / carrier re-test"""
import sys, time, pickle, os, itertools
from d6s import *
import os as _os
PK = _os.environ.get('D6PK', 'd6j2.pkl')
F1 = [('P', 0), ('Q', 1), ('T4', 1)]; F3 = [('Q', 0), ('T0', 1)]; FH = [('P', 1), ('T0', 0)]
if _os.environ.get('D6POW') == 'towers': F1 = [('T4', 1)]; F3 = [('T0', 1)]; FH = [('T0', 0)]
SPEC = {'R1': (True, 1, 'T4', F1), 'R3': (True, 1, 'T3', F1),
        'R4': (False, 3, 'T1', F3), 'R5': (True, 3, 'T1', F3), 'R6': (True, 3, 'T0', F3),
        'H1': (True, 2, 'T4', FH), 'H2': (True, 2, 'T0', FH), 'H5': (False, 2, 'T0', FH)}
YZ = {'R1': ((-3, 3), (-2, 2)), 'R2': ((-3, 3), (-1, 4)), 'R3': ((0, 3), (-1, 4)), 'R4': ((-1, 4), (0, 5)),
      'R5': ((-1, 4), (0, 5)), 'R6': ((-3, 3), (1, 5)), 'H1': ((-3, 0), (0, 3)), 'H2': ((-3, 0), (0, 4)), 'H5': ((-3, 0), (0, 4))}
K = int(_os.environ.get('D6K', '25'))
if _os.environ.get('D6SPEC') == 'caq':      # closed Unit AQ: P, Q, T1, T4 drive each other
    FQ = [('Q', 0), ('T4', 0)]
    SPEC = {'A0s': (True, 0, 'Q', FQ), 'A0p': (False, 0, 'Q', FQ), 'A5s': (True, 5, 'Q', [('P', 1)]),
            'Ta': (True, 4, 'T1', [('P', 0), ('T1', 1)]), 'Tb': (True, 5, 'T1', [('P', 1)]),
            'Tc': (False, 3, 'T1', [('Q', 0), ('T1', 0)]), 'Tc2': (True, 2, 'T1', [('P', 1)]), 'Td': (True, 3, 'T1', [('Q', 0), ('T1', 0)])}
    YZ = {m: ((-4, 4), (-2, 5)) for m in SPEC}
def load(): return pickle.load(open(PK, 'rb')) if os.path.exists(PK) else {'cand': {}, 'pair': {}}
def save(db): pickle.dump(db, open(PK, 'wb'))
def okpair(db, a, i, b, j):
    return (i, j) in db['pair'][(a, b)] if a < b else (j, i) in db['pair'][(b, a)]
if __name__ == '__main__':
    db = load(); T = time.time()
    if sys.argv[1] == 'cand':
        m, x0, x1 = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        st, f, v, pwb = SPEC[m]
        yz = eval(_os.environ['D6YZ']) if _os.environ.get('D6YZ') else YZ[m]
        r = scan4([], m, st, f, v, pwb, ((x0, x1),) + yz, cap=4.0)
        old = db['cand'].get(m, [])
        allc = sorted(set(old) | {(s, (m, st, f, p, v, pw)) for s, p, pw in r})
        db['cand'][m] = allc[:K] if not _os.environ.get('D6REPLACE') else sorted({(s, (m, st, f, p, v, pw)) for s, p, pw in r})[:K]; db['pair'] = {k: v for k, v in db['pair'].items() if m not in k}
        print(m, len(r), 'kept', len(db['cand'][m]), db['cand'][m][:2])
    elif sys.argv[1] == 'pairs':
        ms = sorted(db['cand'])
        for a, b in itertools.combinations(ms, 2):
            if (a, b) in db['pair']: continue
            ok = set()
            for i, (_, ma) in enumerate(db['cand'][a]):
                for j, (_, mb) in enumerate(db['cand'][b]):
                    try: A = build([ma, mb])
                    except ValueError: continue
                    if not errs(A.d): ok.add((i, j))
            db['pair'][(a, b)] = ok; print(a, b, len(ok), round(time.time() - T, 1))
            if time.time() - T > 3.3: break
        print('pairs done', len(db['pair']), 'of', len(ms) * (len(ms) - 1) // 2)
    elif sys.argv[1] == 'pick':
        ms = sorted(db['cand']); bad = db.get('bad', set()); sols = []
        def rec(k, sel, sc):
            if len(sols) >= 40 or time.time() - T > 2: return
            if k == len(ms): sols.append((sc, list(sel))); return
            m = ms[k]
            for i, (s, _) in enumerate(db['cand'][m]):
                if all(okpair(db, ms[t], sel[t], m, i) for t in range(k)):
                    sel.append(i); rec(k + 1, sel, sc + s); sel.pop()
        rec(0, [], 0); sols.sort()
        print(len(sols), 'tuples;', sols[:3])
        for sc, sel in sols:
            mods = [db['cand'][m][i][1] for m, i in zip(ms, sel)]
            try: A = build(mods)
            except ValueError: continue
            if errs(A.d): continue
            bad_ = [m[0] for m in mods if (m[2] in HOST and not hostable(A, m[0])) or (m[2] not in HOST and carriable(A, m[0]) is None)]
            print(sc, sel, 'unhostable / uncarriable:', bad_)
            if not bad_: db['pick'] = mods; print(mods); break
            if time.time() - T > 4.5: break
    save(db)

def fullok(mods, light=False):
    try: A = build(mods)
    except ValueError: return False
    if errs(A.d): return False
    chk = mods if not light else [m for m in mods[:-1] if m[2] not in HOST] + [mods[-1]]
    for m in chk:
        if m[2] in HOST:
            if not hostable(A, m[0]): return False
        elif carriable(A, m[0]) is None: return False
    return True

def dfs(order, cap=4.5, prefix=()):
    db = load(); T = time.time(); best = [0, None]; nodes = [0]
    order = [m for m in order if m not in [p[0] for p in prefix]]
    def rec(k, sel):
        if time.time() - T > cap: return True
        if k > best[0]: best[:] = [k, list(sel)]
        if k == len(order): return True
        m = order[k]
        for i, (s, mod) in enumerate(db['cand'][m]):
            if not all(okpair(db, order[t], sel[t][0], m, i) for t in range(k)): continue
            if not all(okpair(db, pm, pi, m, i) for pm, pi in pidx): continue
            nodes[0] += 1
            if not fullok(list(prefix) + [x[1] for x in sel] + [mod]): continue
            sel.append((i, mod))
            if rec(k + 1, sel): return True
            sel.pop()
        return False
    pidx = [(p[0], [c[1] for c in db['cand'][p[0]]].index(p)) for p in prefix]
    rec(0, [])
    print('depth', best[0], 'of', len(order), 'nodes', nodes[0], round(time.time() - T, 1))
    print(list(prefix) + [x[1] for x in (best[1] or [])])
    return best
if __name__ == '__main__' and sys.argv[1] == 'dfs':
    import ast
    dfs(sys.argv[2].split(','), prefix=tuple(ast.literal_eval(sys.argv[3])) if len(sys.argv) > 3 else ())
