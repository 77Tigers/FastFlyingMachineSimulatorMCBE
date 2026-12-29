"""Does a detour over a neighbour graph help an ordinary flyer? detour.py EXE LEGS FACTOR: from built flyers (out/made, 1 x the steps), LEGS times: `detour` goes on with a neighbour graph and then with its own again, `stay` goes on twice with its own; the same steps, always from the lightest so far. """
import os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, legs, factor = os.path.abspath(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]); os.makedirs('out/detour', exist_ok=True)
NEAR = {'pl10_nineteen_segments_3bps': ['pl10_twenty_one_segments_3bps', 'pl11_nineteen_segments_3bps'], 'pl14_twenty_one_segments_333': ['pl14_twenty_two_segments_333', 'pl14_twenty_four_segments_333'], 'pl19_loop_of_6_and_chains_357': ['pl19_three_blocks_from_18_357', 'pl19_one_pulled_back_357']}
def run(timing, start, seed, out):
    words = [l for l in open(timing) if l.startswith('word')]; steps = int(factor * 4e6 / (40 + sum(w.count('1') for w in words)))
    l = graphs.loads_in(subprocess.run([exe, 'build', '--timing', timing, '--from', start, '--steps', str(steps), '--seed', str(seed), '-o', out], capture_output=True, text=True).stdout); return next_step.level(l) if l else 99
def one(job):
    n, s, way = job; best = f'out/made/{n}_1.0_{s}.flyer'; y = first = next_step.level(graphs.look(exe, best)[1]); said = [round(y, 2)]
    for leg in range(legs):
        a, b = f'out/detour/{n}_{s}_{way}_{leg}a.flyer', f'out/detour/{n}_{s}_{way}_{leg}b.flyer'; t = compare.timing(n)
        if way == 'detour':
            z = run(compare.timing(NEAR[n][leg % 2]), best, 10 * s + leg, a); said.append(f'({z:.2f})')
            if z == 99: continue
        else:
            z = run(t, best, 10 * s + leg, a)
            if z < y: y, best = z, a
        z = run(t, a if way == 'detour' else best, 100 * s + leg, b); said.append(round(z, 2))
        if z < y: y, best = z, b
    return first, y, said
for n in NEAR:
    for way in ('stay', 'detour'):
        with ThreadPoolExecutor(2) as pool: v = list(pool.map(one, [(n, s, way) for s in range(1, 9)]))
        print(f'{n:30} {way:7} start {st.mean(x[0] for x in v):.2f} end {st.mean(x[1] for x in v):.2f} best {min(x[1] for x in v):.2f}', [x[2] for x in v][:3], flush=True)
