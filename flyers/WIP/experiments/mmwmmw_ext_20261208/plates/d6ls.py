"""Local search over closed-AQ module choices with the load estimate of d6jl (each run < 5 s, resumable).
   python d6ls.py STATE init | step [seed] | show | write PICK"""
import sys, time, pickle, random, os
from d6s import *
from d6j2 import load
from d6jl import jointL, RES
ROLES = {'T1@5': ['Ta'], 'T1@4': ['Td'], 'Q@1': ['A0s'], 'T1@3': ['Tc', 'Tc2'], 'T1@0': ['Tb'], 'Q@0': ['A5s', 'A0p']}
T = time.time(); ST = sys.argv[1] + '_ls.pkl'; cmd = sys.argv[2]; db = load()
st = pickle.load(open(ST, 'rb')) if os.path.exists(ST) and cmd != 'init' else {}
def ev(mods, Lmax=None):
    try: A = build(mods)
    except ValueError: return None
    if errs(A.d): return None
    ok, sol, L = jointL(mods, budget=0.4, Lmax=Lmax)
    return L if ok else None
if cmd == 'init':
  rnd = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 0); st = {'L': None}
  while st['L'] is None and time.time() - T < 4.0:
    mods = []
    for r, names in ROLES.items():
        opts = [c[1] for n in names for c in db['cand'].get(n, [])][:12]; rnd.shuffle(opts)
        for mo in opts:
            try: A = build(mods + [mo])
            except ValueError: continue
            if not errs(A.d): mods.append(mo); break
        else: break
    else: st = {'mods': mods, 'L': ev(mods), 'tried': set()}
  print('init L', st['L'])
elif cmd == 'step':
    rnd = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else None)
    mods = st['mods']; L = st['L'] or 99
    while time.time() - T < 4.0:
        i = rnd.randrange(len(mods)); role = list(ROLES)[i]
        opts = [c[1] for n in ROLES[role] for c in db['cand'].get(n, [])]; rnd.shuffle(opts)
        for mo in opts[:6]:
            if time.time() - T > 4.0: break
            new = mods[:i] + [mo] + mods[i + 1:]
            key = (tuple(map(repr, new)), L)
            if key in st['tried']: continue
            st['tried'].add(key)
            L2 = ev(new, Lmax=L - (0 if rnd.random() < 0.3 else 1))
            if L2 is not None and L2 <= L:
                print('L', L, '->', L2, role, mo[3], mo[5]); mods = new; L = L2; break
    st['mods'], st['L'] = mods, L; print('L', L, round(time.time() - T, 1))
elif cmd == 'show':
    print(st['L']); [print(' ', m) for m in st['mods']]
    ok, sol, L = jointL(st['mods'], budget=2.0); print('L', L)
    for b in ('P', 'Q', 'T1', 'T4'): print(b, [RES['loads'].get((b, t)) for t in range(6)])
elif cmd == 'write':
    open(sys.argv[3] + '.py', 'w').write('MODS = ' + repr(st['mods']) + '\n')
pickle.dump(st, open(ST, 'wb'))
