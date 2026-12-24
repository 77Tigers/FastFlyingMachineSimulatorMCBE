"""Whole flyers from nothing, by a solver: tiny.py PL WORD WORD .. [--out FLYER]   WORD: 1 for each tick at which a segment starts a move, like 10000 10100.
Unlike the constructor a piston may fire more than once per cycle, each time for the same segment: at speeds between 1.67 and 2.5 bps that takes fewer pistons."""
import argparse, itertools, json, os, random, subprocess, sys, time, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'tools'))
import exact_layout as X

def pistons(c, words, victim, sticky, most):
    """All ways in which one piston can make some of the moves of a segment, as (moves, fires, the ticks at which it moves itself). Something has to move whenever it does."""
    V = X.Track(c, words[victim]); anyone = {t for w in words for t in w}; back = 2 if sticky else 0; out = []
    for n in range(1, most + 1):
        for F in itertools.combinations(sorted((t - back) % c for t in words[victim]), n):
            ways = [[]]
            for i, f in enumerate(F):
                g = F[(i + 1) % n] + (c if i == n - 1 else 0)
                need = V.made(g + back) - V.made(f + back)
                room = [t for t in range(f + 4, g - 1) if t % c in anyone]
                # moves of itself from this shot to the next one: as many as its victim makes
                some = [p for p in itertools.combinations(room, need) if all(b - a >= 2 for a, b in zip(p, p[1:]))]
                ways = [w + [t % c for t in p] for w in ways for p in some]
            out += [(sorted((f + back) % c for f in F), list(F), sorted(w)) for w in ways]
    return out

def world(c, words, slime, most, kinds=(False, True), victims=None):
    spots, shares = [], []
    for v in range(len(words)) if victims is None else victims:
        for sticky in kinds:
            for moves, fires, own in pistons(c, words, v, sticky, most):
                # x: so that the lists of roles start at 0. Anyone may carry it
                spots.append(dict(victim=v, sticky=sticky, face=-1 if sticky else 1, column=len(spots), roles=[dict(moves=own, fire=fires[0], fires=fires, hold=0, x=0, carry=[[True, []]] * c, wait=[], shoves=[])]))
                shares.append(dict(victim=v, arrow=0, pull=sticky, moves=moves, shoves=[], pistons=1, spots=[len(spots) - 1]))
    return dict(c=c, segments=words, slime=slime, cells=[], pistons=[], at=[], spots=spots, plates=[0] * len(spots), shares=shares, groups=[dict(victim=v, counts=[len(w)]) for v, w in enumerate(words)])

def possible(w):
    return all(set(s) == {t for sh in w['shares'] if sh['victim'] == v for t in sh['moves']} for v, s in enumerate(w['segments']))

def write(w, W, found, out, exe, limit):
    """As a flyer, and what the simulator thinks of it."""
    c = w['c']; quiet = min(range(c), key=lambda t: sum(W.segments[s].goes(t - 1) for s, *_ in found['cells'])); listed = lambda these: ','.join(map(str, these)) or '-'
    lines = [f"word {''.join('1' if t in s else '0' for t in range(c))} {'slime' if g else 'honey'}" for s, g in zip(w['segments'], w['slime'])]
    lines += [f"cell {s} {k.replace('(', ':').replace(')', '')} {y} {z} {x}" for s, k, y, z, x in found['cells']]
    for i, (d, (y, z, x)) in enumerate(found['pistons']):
        r = d['roles'][0]; fire = min(r['fires'], key=lambda f: (quiet - f) % c)  # what it did last is what counts for how it looks now
        lines += [f"piston {d['victim']} {int(d['sticky'])} {d['face']} {i} {y} {z} {x}", f"role {fire} 0 0 {listed(r['moves'])} - - " + ' '.join(['*'] * c)]
    text = os.path.splitext(out)[0] + '.txt'; open(text, 'w').write('\n'.join(lines))
    return subprocess.run([exe, 'arrange', '-', text, out, str(limit)], capture_output=True, text=True)

def ask(words, slime, pl, out=None, seconds=60, jobs=1, side=3, long=8, most=9, exe=str(X.ROOT / 'target/release/graph-construct.exe'), fewest=False):
    c = len(words[0]); words = [[t for t, on in enumerate(w) if on == '1'] for w in words]; w = world(c, words, slime, most)
    if not possible(w): return 'no way', 0, '', []
    W = X.World(w); n = len(words); began = time.time()
    a = types.SimpleNamespace(pl=pl, hard=not fewest, fewest=fewest, quiet=True, near=0, shift=0, no_hint=True, verbose=False, slick=False, set='', relays=True, time=seconds, jobs=jobs, pin=0)
    low = -(side // 2); room = {s: {(y, z, x) for y in range(low, low + side) for z in range(low, low + side) for x in range(-(long // 2), long - long // 2)} for s in range(n)}
    one = X.Turn(W.segments, list(range(n)), (1, 0, 0, 1), 0, 0, 0)
    found, total, loads = X.solve(a, random.Random(1), w, W, [one], list(range(n)), {s: one for s in range(n)}, dict(cells=[], pistons=[]), list(range(n)), room)
    if total is None: return {'INFEASIBLE': 'none'}.get(loads, '?'), time.time() - began, '', []
    said = write(w, W, found, out, exe, pl) if out else None
    return 'yes', time.time() - began, said and (said.stdout + said.stderr).strip(), found['cells'] + [(d['victim'], 'pull' if d['sticky'] else 'push', d['roles'][0]['fires'], *at) for d, at in found['pistons']]

if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__); add = arg.add_argument
    add('pl', type=int); add('words', nargs='+'); add('--same', action='store_true', help='all of the same glue'); add('--out'); add('--time', type=float, default=60); add('--jobs', type=int, default=6); add('--side', type=int, default=3); add('--long', type=int, default=8); add('--fewest', action='store_true')
    a = arg.parse_args(); print(*ask(a.words, [a.same or i % 2 == 0 for i in range(len(a.words))], a.pl, a.out, a.time, a.jobs, a.side, a.long, fewest=a.fewest), sep='\n')
