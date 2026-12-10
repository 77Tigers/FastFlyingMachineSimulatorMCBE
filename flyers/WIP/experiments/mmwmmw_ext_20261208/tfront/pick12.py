"""Lighter merged front bodies for n4_37 / n4_38: pick each power option (powopts12.pkl) and each carrier's rot90
image so that the slime pieces of one tower word lie close together in one quarter, then hand the design to
merge12.py (one body M<word>S_<j> per word and quarter, pieces still apart).  Cost of a word = Manhattan MST over its pieces (closest cells, minus 1 = glue cells needed at best).
Combinations in order of total cost are checked whole (no new checker error) until one is clean.
usage: python pick12.py OUT.pkl [--nocarriers]   (RING=../s1t/s12norb.pkl: ring + n4_33's carriers)"""
import sys, os, pickle, time, itertools
sys.path.insert(0, '../../../../../tools')
from slot_closure import PRESETS
t0 = time.time()
d = pickle.load(open(os.environ.get('RING', '../s1t/s12norb.pkl'), 'rb'))
opts = pickle.load(open('powopts12.pkl', 'rb'))
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
def rotv(v): return (v[0], v[2], -v[1])
def rk(c, k):
    for _ in range(k): c = rot(c)
    return c
flip = {'S': 'H', 'H': 'S'}
TW = {(0, 0, 1, 1, 1, 1): 'T0', (1, 1, 0, 0, 1, 1): 'T2', (1, 1, 1, 1, 0, 0): 'T4'}
# members: carriers F<i> (cells of F<i>_k, k = image index) and power duties (option, image index)
mem = {}   # word -> list of (label, [candidates]); candidate = (cells of the S image {cell: kind}, build info)
NOF = '--nocarriers' in sys.argv   # carriers stay separate 1-cell bodies; only the power cells are grouped
for i in ([] if NOF else sorted({n[1:-2] for n in d.bodies if n[0] == 'F'})):
    B = [d.bodies[f'F{i}_{j}'] for j in range(4)]
    w = TW[tuple(B[0].word)]
    cands = [(dict(B[k].cells), ('F', i, k)) for k in range(4) if B[k].mat == 'S']
    mem.setdefault(w, []).append((f'F{i}', cands))
for s, os_ in opts.items():
    cands = []
    for o in os_:
        _, wn, kind, mat, q, g, v = o
        m = mat; qq, gg, vv = q, g, v
        for k in range(4):
            if m == 'S':
                cands.append(({qq: ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in vv))), gg: ('G',)}, ('P', o, k)))
            qq, gg, vv, m = rot(qq), rot(gg), rotv(vv), flip[m]
    mem.setdefault(os_[0][1], []).append((s, cands))
def dist(a, b):
    return min(abs(x[0] - y[0]) + abs(x[1] - y[1]) + abs(x[2] - y[2]) for x in a for y in b) - 1
def mst(pieces):
    n = len(pieces); inT = {0}; c = 0
    while len(inT) < n:
        best = min((dist(pieces[i], pieces[j]), j) for i in inT for j in range(n) if j not in inT)
        c += max(0, best[0]); inT.add(best[1])
    return c
def overlap(cs):
    seen = set()
    for x in cs:
        for c in x:
            if c in seen: return True
            seen.add(c)
    return False
ranked = {}
for w, ms in mem.items():
    combos = []
    for pick in itertools.product(*[c for _, c in ms]):
        cells = [p[0] for p in pick]
        if overlap(cells): continue
        combos.append((mst(cells), pick))
    combos.sort(key=lambda x: x[0]); ranked[w] = combos[:40]
    print(w, [lab for lab, _ in ms], 'combos', len(combos), 'best MST glue', combos[0][0], f'{time.time() - t0:.1f}s')
def build(picks):
    e = pickle.loads(pickle.dumps(d)); k = 0
    for n in [n for n in e.bodies if n[0] == 'F' and not NOF]: del e.bodies[n]
    for w, pick in picks.items():
        word = tuple(1 if c == 'm' else 0 for c in PRESETS[w])
        for cells, info in pick:
            for j in range(4):
                m = 'S' if j % 2 == 0 else 'H'
                n = f'M{w}S_{j}'
                B = e.bodies[n] if n in e.bodies else e.body(n, word, m)
                D0 = B.D[0]
                for c, kind in cells.items():
                    cj = rk(c, j)
                    if kind[0] == 'O':   # rotate the observer's facing with the cell
                        v = NB[kind[1]]
                        for _ in range(j): v = rotv(v)
                        kind = ('O', NB.index(v))
                    B.cells[cj] = kind
            k += 1
    return e
# carrier cells are stored in their body frame already; power option cells are in the body frame too (powopts12)
best = None
cur = {w: ranked[w][0] for w in ranked}    # start from each word's cheapest pick, then fix words one by one
for w in sorted(ranked, key=lambda w: -len(mem[w])):
    for cand in ranked[w]:
        trial = dict(cur); trial[w] = cand
        e = build({x: c[1] for x, c in trial.items()}); err = e.check()
        if not any(x[2].startswith('M' + w) for x in err if isinstance(x[2], str)) or not err:
            cur = trial; break
        if time.time() - t0 > 4.5: break
e = build({x: c[1] for x, c in cur.items()})
if not e.check(): best = (sum(c[0] for c in cur.values()), {x: c[1] for x, c in cur.items()}, e)
if best is None: print('no clean combination', f'{time.time() - t0:.1f}s'); sys.exit(1)
print('picked total MST glue', best[0], {w: [i[1][1] if i[1][0] == 'F' else i[1][1][0] for i in p] for w, p in best[1].items()}, f'{time.time() - t0:.1f}s')
pickle.dump(best[2], open(sys.argv[1], 'wb'))
