"""How fast are programs that build the same flyers? fast.py EXE..: 7 graphs, one after the other in turns, 8 builders; the clock against the first program, and whether all came out the same."""
import math, os, re, statistics as st, subprocess, sys, time
G = os.path.join('..', 'why_not_enough_20261229', 'out', 'graphs'); H = os.path.join('..', 'why_not_enough_20261229', 'graphs')
files = [f'{H}/{n}.t' for n in ('tune_250_18_1', 'tune_300_21_0', 'tune_333_16_1', 'tune_333_15_0', 'tune_357_28_0')] + [f'{G}/pl14_twenty_one_segments_333.t', f'{G}/pl10_nineteen_segments_3bps.t']; exes = [os.path.abspath(e) for e in sys.argv[1:]]; t = {e: [] for e in exes}; same = True
for seed in range(1, 4):
    for f in files:
        got = set()
        for e in exes if seed % 2 else exes[::-1]:
            b = time.perf_counter(); said = subprocess.run([e, 'build', '--timing', f, '--steps', '30000', '--seed', str(seed)], capture_output=True, text=True).stdout; t[e].append(time.perf_counter() - b); got.add(re.search(r'loads \[.*?\]', said)[0])
        same &= len(got) == 1
for e in exes: r = [math.log(a / b) for a, b in zip(t[e], t[exes[0]])]; print(f'{os.path.basename(e):14} {sum(t[e]):6.1f} s  x{math.exp(st.mean(r)):.3f} +- {st.stdev(r) / len(r) ** .5:.3f}')
print('all the same flyers' if same else 'NOT the same flyers')
