"""Import a working flyer into a tools/spacetime.py Design (bodies, words, pistons with fire slots and victims).

Usage: python tools/flyer_to_spacetime.py FILE PERIOD_SLOTS [--check]
       (from Python: design_from_flyer(path, period_slots) -> (Design, info))

Pistons, redstone blocks and observers get their roles from `hoptrace` (first cycle after tick 0); glue bodies are
the same-material components of the flyer, named by the body whose redstone block / observer they hold, or by
size order when that is ambiguous.  Body-local coordinates are the positions at tick 0 (slot 0)."""
import sys, re, subprocess, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tools'))
from fastflyer import Flyer, Kind
from spacetime import Design, Piston, nb

EXE = ROOT / 'target' / 'release'


def hoptrace(path, slots):
    out = subprocess.run([str(EXE / 'hoptrace'), str(path), str(slots * 2 * 4), '0', str(slots * 2)],
                         capture_output=True, text=True, env=dict(__import__('os').environ, HOP_POS='1')).stdout
    words, items, cur = {}, [], None
    for line in out.splitlines():
        m = re.match(r'word (\w) (\w+)', line)
        if m: words[m.group(1)] = m.group(2).split()[0] if ' ' in m.group(2) else m.group(2); continue
        m = re.match(r'\s*(\d+) (P\+x|S-x|RB|ob)\s+(.*)$', line)
        if m:
            toks = m.group(3).split('|')[0].split()
            cur = dict(id=int(m.group(1)), kind=m.group(2), roles=toks)
            items.append(cur); continue
        m = re.match(r'\s+at\s+(-?\d+) (-?\d+) (-?\d+)', line)
        if m and cur is not None: cur['at'] = tuple(int(x) for x in m.groups())
    return words, items


def design_from_flyer(path, slots=6):
    words, items = hoptrace(path, slots)
    f = Flyer.load(path)
    blocks = dict(f.blocks())
    glue = {p: b.kind for p, b in blocks.items() if b.kind in (Kind.SLIME, Kind.HONEY)}
    comps, seen = [], set()
    for p in glue:
        if p in seen: continue
        comp, st = set(), [p]; seen.add(p)
        while st:
            x = st.pop(); comp.add(x)
            for q in nb(x):
                if q in glue and q not in seen and glue[q] == glue[p]: seen.add(q); st.append(q)
        comps.append(comp)
    owner = {}
    for it in items:
        if it['kind'] in ('RB', 'ob'):
            rides = collections.Counter(t[1] for t in it['roles'] if t.startswith('r'))
            it['body'] = rides.most_common(1)[0][0]
            for ci, comp in enumerate(comps):
                if any(q in comp for q in nb(it['at'])): owner.setdefault(ci, collections.Counter())[it['body']] += 1
    names = {}
    for ci, cnt in owner.items(): names[ci] = cnt.most_common(1)[0][0]
    d = Design()
    for ci, comp in enumerate(comps):
        n = names.get(ci, f'X{ci}')
        mat = 'S' if glue[next(iter(comp))] == Kind.SLIME else 'H'
        w = tuple(1 if ch == 'm' else 0 for ch in words.get(n, 'mmmmmm'))
        d.body(n, w, mat)
        d.glue(n, *comp)
    for it in items:
        if it['kind'] == 'RB': d.rb(it['body'], it['at'])
        elif it['kind'] == 'ob': d.obs(it['body'], it['at'], blocks[it['at']].direction)
    for it in items:
        if it['kind'] not in ('P+x', 'S-x'): continue
        sticky = it['kind'] == 'S-x'
        fs = [i for i, t in enumerate(it['roles']) if t.startswith('F')][0]
        victim = it['roles'][fs][1] if not sticky else it['roles'][(fs + 1) % 6][1]
        disp = fs - (1 if fs == 5 else 0)
        pf = (it['at'][0] + disp, it['at'][1], it['at'][2])
        d.piston(f"{it['kind'][0]}{it['id']}", sticky, fs, pf, victim)
    return d, dict(words=words, items=items)


if __name__ == '__main__':
    d, info = design_from_flyer(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
    for b in d.bodies.values():
        print(b.name, b.mat, ''.join('m' if x else 'w' for x in b.word), len(b.cells), 'cells')
    for p in d.pistons: print(p.name, 'sticky' if p.sticky else 'push', 'f', p.f, 'victim', p.victim, 'P0', p.P[0])
    if '--check' in sys.argv:
        errs = d.check()
        print('checker errors', len(errs))
        for e in errs[:30]: print(' ', e)
        d.report()
