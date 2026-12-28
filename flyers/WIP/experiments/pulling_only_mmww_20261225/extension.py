"""A chain that goes backwards and is only pulled: each segment starts 2 ticks before the one in front of it, and move k is pulled by the k-th one in front. extension.py EXE MOVES CYCLE LONG STEPS SEEDS [ENGINE STARTS]
In front is an engine of segments that may do anything to each other (pushes too), only to drive the chain: its weight does not count. Prints the loads along the chain, from the engine to the back."""
import os, re, subprocess, sys
exe, m, C, long, steps, seeds = os.path.abspath(sys.argv[1]), *map(int, sys.argv[2:7]); engine = [int(x) for x in sys.argv[7].split(',')] if sys.argv[7:] else list(range(0, C, 2)); here = os.path.dirname(os.path.abspath(__file__))
word = lambda s: ''.join('1' if (t - s) % C in range(0, 2 * m, 2) else '0' for t in range(C)); E = len(engine); starts = engine + [(engine[0] - 2 * i) % C for i in range(1, long + 1)]
free = subprocess.run([exe, 'free', *map(word, engine)], capture_output=True, text=True).stdout.splitlines(); lines = [f'word {word(s)}' for s in starts] + [l for l in free if l.startswith('arrow')]
for i in range(long):
    for k in range(1, m + 1):  # the k-th one in front: in the chain, or any of the engine that starts at the right time
        lines += [f'arrow {E + i} pull {E + i - k}'] if i >= k else [f'arrow {E + i} pull {e}' for e in range(E) if (engine[e] - starts[E + i]) % C == 2 * k]
path = os.path.join(here, 'out', f'ext{m}_{C}'); open(path + '.t', 'w').write('\n'.join(lines) + '\n'); print(f'{10 * m / C:.2f} bps, engine {engine}')
for s in range(1, seeds + 1):
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(s), '-o', f'{path}_{s}.flyer'], capture_output=True, text=True); r = re.search(r'loads \[(.*?)\]', said.stdout); l = [int(x) for x in r[1].split(',')] if r else None
    print('  chain', l[E:] if l else (said.stdout + said.stderr).strip()[-200:], '| engine', l and sorted(l[:E], reverse=True), '' if l and '(0 problems)' in said.stdout else 'does not fly', flush=True)
