"""Smallest front word set that both powers n4_27's 12 stickies and drives itself, with the ring as a carrier only in
its light slots (16 there: 2 spare riders per ring body and slot).  Slot level (tools/slot_closure.py rules).
Front words: the 4-move words that are not mmwmmw rotations (12).  Ring moves stay as in n4_27 (not modelled).
Power choices per sticky class from tfront/pow2.py ALL (RB or observer on a 2-cell body of that word).
CP-SAT: minimise (number of front words, then the largest front rider count).
usage: python pwsat.py [--max-words K] [--budget SEC] [--no-ring] [--exclude w1,w2]"""
import sys, itertools, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from slot_closure import Closure, PRESETS
from ortools.sat.python import cp_model

POW = {  # sticky class (fire slot) -> words that can power it (tfront/pow2.py ALL, 12-10 06:20)
    'X0Pb': ['wmmmmw', 'wmmmwm', 'wmwmmm'],
    'X0Qb': ['mmmwmw', 'mmwmwm', 'mmwwmm', 'mwmwmm', 'mwwmmm', 'wmwmmm'],
    'X1Pb': ['mwmmmw', 'mwmwmm', 'wmmmmw', 'wmmmwm', 'wwmmmm'],
    'X1Qb': ['mmmwmw', 'mmmwwm', 'mmwmwm', 'mmwwmm', 'mwmwmm', 'wmmmwm'],
    'X2Pb': ['mmwmwm', 'mwmmmw', 'mwmwmm', 'mwwmmm', 'wmwmmm', 'wwmmmm'],
    'X2Qb': ['mmmmww', 'mmmwmw', 'mwmmmw'],
}
argv = sys.argv[1:]
budget = float(argv[argv.index('--budget') + 1]) if '--budget' in argv else 4.0
maxw = int(argv[argv.index('--max-words') + 1]) if '--max-words' in argv else 99
excl = argv[argv.index('--exclude') + 1].split(',') if '--exclude' in argv else []
ringc = '--no-ring' not in argv
RING = {f'M{c}': PRESETS[f'M{c}'] for c in range(3)}
LIGHT = {f'M{c}': {(c + 1) % 6, (c + 4) % 6} for c in range(3)}
ringw = set(RING.values())
FW = [''.join(w) for w in itertools.product('mw', repeat=6) if w.count('m') == 4 and ''.join(w) not in ringw
      and ''.join(w) not in excl]
words = dict(RING); words.update({w: w for w in FW})
C = Closure(words)
t0 = time.time()
m = cp_model.CpModel()
use = {w: m.NewBoolVar(w) for w in FW}
for k, ws in POW.items():
    m.AddBoolOr([use[w] for w in ws if w in use])
m.Add(sum(use.values()) <= maxw)
rid = {(w, s): [] for w in FW for s in range(6) if words[w][s] == 'm'}
ringrid = {(r, s): [] for r in RING for s in LIGHT[r]}
choice = {}
for v in FW:
    wv = C.B[v]
    for t in range(6):
        if not wv[t]: continue
        ys = []
        for kind, f in (('push', t), ('pull', (t - 1) % 6)):
            if kind == 'push' and wv[(t - 1) % 6]: continue
            srcs = [s for s in C.sources(f, v, kind == 'push') if s[3:] in use]
            if not srcs: continue
            src_ok = m.NewBoolVar('')
            m.AddBoolOr([use[s[3:]] for s in srcs]).OnlyEnforceIf(src_ok)
            wp = C.traj(f)
            hosts = [n for n in FW if C.B[n] == wp and n != v]
            for h in hosts:
                y = m.NewBoolVar(''); ys.append(y); choice[(v, t, kind, f, h)] = y
                m.AddImplication(y, use[h]); m.AddImplication(y, src_ok)
                for s in range(6):
                    if C.B[h][s]: rid[(h, s)].append(y)
            car = C.carriers(f, v, kind == 'pull')
            ok = True; per = {}
            for s, cs in car.items():
                cs2 = [c for c in cs if c in use or (ringc and c in RING and s in LIGHT[c])]
                if not cs2: ok = False; break
                per[s] = cs2
            if not ok: continue
            y = m.NewBoolVar(''); ys.append(y); choice[(v, t, kind, f, 'hop')] = y
            m.AddImplication(y, src_ok)
            for s, cs in per.items():
                zs = [m.NewBoolVar('') for _ in cs]
                m.Add(sum(zs) == y)
                for c, z in zip(cs, zs):
                    if c in use: m.AddImplication(z, use[c]); rid[(c, s)].append(z)
                    else: ringrid[(c, s)].append(z)
                    choice[(v, t, kind, f, 'hop', s, c)] = z
        if ys: m.Add(sum(ys) == 1).OnlyEnforceIf(use[v]); m.Add(sum(ys) == 0).OnlyEnforceIf(use[v].Not())
        else: m.Add(use[v] == 0)
for k, xs in ringrid.items(): m.Add(sum(xs) <= 2)
top = m.NewIntVar(0, 40, 'top')
for k, xs in rid.items(): m.Add(sum(xs) <= top)
nw = sum(use.values())
m.Minimize(100 * nw + top)
sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds = budget; sol.parameters.num_workers = 8
st = sol.Solve(m)
print(sol.StatusName(st), f'{time.time() - t0:.1f}s')
if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    U = [w for w in FW if sol.Value(use[w])]
    print('words', U, 'top riders', sol.Value(top))
    for k, ws in POW.items(): print(' ', k, [w for w in ws if w in U])
    pk = [k for k, y in choice.items() if sol.Value(y)]
    for k in sorted(k for k in pk if len(k) == 5):
        v, t, kind, f, h = k
        car = sorted((kk[5], kk[6]) for kk in pk if len(kk) == 7 and kk[:5] == k)
        print(f'  {v}@{t}: {kind} fired {f} ' + (f'rigid on {h}' if h != 'hop' else 'hop ' + ' '.join(f'{s}:{b}' for s, b in car)))
    for w in U: print('  riders', w, ' '.join(f'{s}:{sum(sol.Value(x) for x in rid[(w, s)])}' for s in range(6) if (w, s) in rid))
    for r in RING: print('  ring', r, ' '.join(f'{s}:+{sum(sol.Value(x) for x in ringrid[(r, s)])}' for s in sorted(LIGHT[r])))
