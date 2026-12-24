"""tiny.py, but power only from redstone blocks, and pistons may stay out for as long as they have power.
one:    redstone.py one PL WORD WORD .. [--out FLYER]
search: redstone.py search PL SEGMENTS MOVES CYCLE [--hold N] [--even] [--limit SECONDS]    all sets of words
Nothing shared is changed: exact_layout.py is read, one line is changed in memory (no rods, no observers), and it runs from there."""
import argparse, itertools, os, sys, time, types, random, collections
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *['..'] * 4)); FIVE = os.path.join(ROOT, 'flyers/WIP/experiments/five_directions_20261224')
sys.dont_write_bytecode = True
X = types.ModuleType('exact_layout'); X.__file__ = os.path.join(ROOT, 'tools', 'exact_layout.py'); sys.modules['exact_layout'] = X
text = open(X.__file__, encoding='utf8').read(); old = "if s in free or is_now: v = M.new_bool_var(''); face"; assert text.count(old) == 1
exec(compile(text.replace(old, "if s in free or is_now: v = M.new_constant(0); face"), X.__file__, 'exec'), X.__dict__)
sys.path.insert(0, FIVE)
import tiny as T
HOLD = 4

def start(hold):
    global HOLD; HOLD = hold

def pistons(c, words, victim, sticky, most):
    V = X.Track(c, words[victim]); anyone = {t for w in words for t in w}; out = []
    for n in range(1, most + 1):
        for B in itertools.combinations(sorted(words[victim]), n):
            for H in itertools.product(range(HOLD + 1), repeat=n):
                fires = [t - 2 - h if sticky else t for t, h in zip(B, H)]; after = [*fires[1:], fires[0] + c]
                if any(g < f + 4 + h for f, g, h in zip(fires, after, H)): continue
                ways = [[]]
                for i, (f, g) in enumerate(zip(fires, after)):
                    t0, t1 = (f + 2 + H[i], g + 2 + H[(i + 1) % n]) if sticky else (f, g)
                    need = V.made(t1) - V.made(t0); room = [t for t in range(f + 4 + H[i], g - 1) if t % c in anyone]
                    some = [p for p in itertools.combinations(room, need) if all(b - a >= 2 for a, b in zip(p, p[1:]))]
                    ways = [w + [t % c for t in p] for w in ways for p in some]
                out += [(list(B), sorted((f % c, h) for f, h in zip(fires, H)), sorted(w)) for w in ways]
    return out

def world(c, words, slime, most, kinds=(False, True), victims=None):
    spots, shares = [], []
    for v in range(len(words)):
        for sticky in kinds:
            for moves, shots, own in pistons(c, words, v, sticky, most):
                spots.append(dict(victim=v, sticky=sticky, face=-1 if sticky else 1, column=len(spots), roles=[dict(moves=own, shots=shots, x=0, carry=[[True, []]] * c, wait=[], shoves=[])]))
                shares.append(dict(victim=v, arrow=0, pull=sticky, moves=moves, shoves=[], pistons=1, spots=[len(spots) - 1]))
    return dict(c=c, segments=words, slime=slime, cells=[], pistons=[], at=[], spots=spots, plates=[0] * len(spots), shares=shares, groups=[dict(victim=v, counts=[len(w)]) for v, w in enumerate(words)])
T.world = world

def words(c, m): return [w for w in itertools.combinations(range(c), m) if m == 1 or all((b - a) % c >= 2 for a, b in zip(w, w[1:] + w[:1]))]

def sets(c, n, m, even):
    """All sets of different words, one of each class of turns in time."""
    all_ = [w for w in words(c, m) if not even or all(t % 2 == 0 for t in w)]; seen = set()
    turn = lambda S, k: tuple(sorted(tuple(sorted((t + k) % c for t in w)) for w in S))
    return [k for S in itertools.combinations_with_replacement(all_, n) for k in [min(turn(S, k) for k in range(c))] if k not in seen and not seen.add(k)]

def job(a):
    S, c, pl, slime, out, limit, side, long = a; W = [''.join('1' if t in w else '0' for t in range(c)) for w in S]
    return W, slime, T.ask(W, slime, pl, out, limit, 1, side, long)

if __name__ == '__main__':
    arg = argparse.ArgumentParser(); add = arg.add_argument; add('what'); add('pl', type=int); add('rest', nargs='+'); add('--out'); add('--hold', type=int, default=4); add('--even', action='store_true'); add('--limit', type=float, default=20)
    add('--side', type=int, default=3); add('--long', type=int, default=7); add('--total', type=float, default=100); add('--glue', help='like shs: slime, honey, slime')
    a = arg.parse_args(); HOLD = a.hold
    if a.what == 'one':
        for g in [a.glue] if a.glue else map(''.join, itertools.product('s', *['sh'] * (len(a.rest) - 1))):
            r = T.ask(a.rest, [x == 's' for x in g], a.pl, a.out, a.limit, 4, a.side, a.long); print(g, *r, sep='\n')
            if r[0] == 'yes': break
    else:
        n, m, c = map(int, a.rest); began = time.time(); tally = collections.Counter(); live = set()
        todo = [(S, c, a.pl, [x == 's' for x in g], f"{HERE}/runs/pl{a.pl}_{n}x{m}_{c}_{i}{''.join(g)}.flyer", a.limit, a.side, a.long) for i, S in enumerate(sets(c, n, m, a.even)) for g in itertools.product('s', *['sh'] * (n - 1))]
        random.Random(1).shuffle(todo); it = iter(todo)
        with ProcessPoolExecutor(4, initializer=start, initargs=(HOLD,)) as pool:
            while True:
                while len(live) < 8 and time.time() - began < a.total and (j := next(it, None)): live.add(pool.submit(job, j))
                if not live: break
                done, live = wait(live, return_when=FIRST_COMPLETED)
                for d in done:
                    W, g, r = d.result(); tally[r[0]] += 1
                    if r[0] == 'yes': print(*W, g, r[2], flush=True)
        print('PL', a.pl, 'segments', n, 'moves', m, 'cycle', c, 'hold', HOLD, dict(tally), 'of', len(todo), f'{time.time() - began:.0f} s')
