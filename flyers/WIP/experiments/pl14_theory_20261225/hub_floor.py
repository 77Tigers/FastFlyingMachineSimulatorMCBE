"""The least that a segment weighs that pushes and pulls so many others, if nothing else is in the way: hub_floor.py PUSHES PULLS [--own 3 | 4] [--reach R,R..] [--time 40] [--power]
A mmmmww segment, pushed OWN times (and pulled once in slot 4 if that is 3), brings PUSHES pistons that push (in threes that take turns, slots 1 to 3 of their victim) and PULLS that pull (slot 4). All lanes are free, the blocks of all others are left
out, and so is the power of the pistons that it brings (--power: its own pushers need it). Pistons as in loop_of_3_two_at_15, segment 4. REACH: how much further forward than there its own contacts are. A true lower bound in a box of 5 x 5 lanes."""
import argparse, sys, time, copy
import view as V
a = argparse.ArgumentParser(); add = a.add_argument; add('pushes', type=int); add('pulls', type=int); add('--own', type=int, default=3); add('--reach', default='-1,0,1,2'); add('--time', type=float, default=40); add('--power', action='store_true'); add('--start', type=int, default=8); add('--stop', type=int, default=99); add('--size', type=int, default=5); a = a.parse_args()
w, W = V.world('../../../bank/pl15/loop_of_3_two_at_15.flyer'); every = V.pistons(w, W); X = 4
def fresh(p, name, dx=0): q = W.piston(p[0].raw, name); return (q, p[1] + dx, p[2])
own = [p for p in every if p[0].victim == X]; push = [p for p in every if p[0].victim == 2 and not p[0].sticky and X in p[2]]; pull = [p for p in every if p[0].sticky and p[0].victim != X and X in p[2]]
assert len(push) == 3 and pull
for reach in map(int, a.reach.split(',')):
    some = [fresh(p, ('own', p[0].sticky), reach) for p in own][:4] + [fresh(push[i % 3], ('push', i // 3)) for i in range(a.pushes)] + [fresh(pull[0], ('pull', i)) for i in range(a.pulls)]
    if a.own == 4: some = [p for p in some if p[0].key != ('own', True)]
    power = {i for i, p in enumerate(some) if p[0].key == ('own', False)} if a.power else None
    k, t = a.start, time.time(); low, got, layout = V.climb(W, [X], some, k, a.time, size=a.size, power=power, weigh=True, workers=3)
    print(f'pushes {a.pushes} pulls {a.pulls} reach {reach:+}:', f'{low} is the least' if got else f'at least {low}, no more time', f'{time.time() - t:.0f} s', flush=True)
    if got and '--show' in sys.argv: V.show(layout)
