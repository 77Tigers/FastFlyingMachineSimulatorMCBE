"""Is the core all that is missing? core.py EXE(around) FACTOR SEEDS GRAPH SET..: a part of the good flyer is given and nailed down, everything else goes out and is laid out anew as points around it. SET: numbers of the timing file, e.g. 0,4,5,6,7; with ~ in front: all but these; with + in front: given, but not nailed down."""
import os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, factor, seeds, n = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; text = open(compare.timing(n)).read(); words = [l for l in text.splitlines() if l.startswith('word')]; steps = int(factor * 4e6 / (40 + sum(l.count('1') for l in words))); os.makedirs('out/core', exist_ok=True)
for what in sys.argv[5:]:
    named = {int(s) for s in what.strip('~+').split(',')}; given = set(range(len(words))) - named if '~' in what else named; out = sorted(set(range(len(words))) - given); t = f'out/core/{os.getpid()}.t'
    open(t, 'w', newline='\n').write(text.rstrip('\n') + '\n' + ('' if '+' in what else ''.join(f'fixed {s}\n' for s in sorted(given))))
    def one(s):
        r = subprocess.run([exe, 'build', '--timing', t, '--steps', str(steps), '--seed', str(s), '--from', compare.bank(n)], capture_output=True, text=True, env=dict(os.environ, SPOT='1000', AROUND='1', HEAT=os.environ.get('HEAT', '0.1'), BREAK='1', BREAK_SEG=','.join(map(str, out)))); l = graphs.loads_in(r.stdout); return l
    with ThreadPoolExecutor(2) as pool: L = [l for l in pool.map(one, range(1, seeds + 1)) if l]
    v = sorted(next_step.level(l) for l in L); good = graphs.look(exe, compare.bank(n))[1]; top = max(good)
    print(f'{n} given {what}: {len(v)} of {seeds}, middle {st.median(v):.2f}', [round(x, 2) for x in v], '| above the limit:', {s: c for s in range(len(good)) if (c := sum(l[s] > top for l in L))}, flush=True)
