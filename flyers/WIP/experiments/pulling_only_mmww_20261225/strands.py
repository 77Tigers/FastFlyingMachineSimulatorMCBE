"""Backward chains that are only pulled, one or several side by side: strands.py EXE WORD STRANDS LONG STEPS SEEDS [next] [OFFSET,OFFSET..]
WORD: like 101000101000. Every strand goes on 2 ticks earlier with each segment; the strands start OFFSET ticks apart (0 if not given). A segment may be pulled by every segment that is further in front, in all strands, or with `next` only by the next one of its own. In front an engine that may push and pull as it likes drives them;
its weight does not count. Prints per seed the loads along the strands, from the engine to the back, and the middle load of the back half (without the last one, that pulls nobody)."""
import os, re, statistics as st, subprocess, sys
args = [a for a in sys.argv[1:] if a != 'next']; only = 'next' in sys.argv; exe, w = os.path.abspath(args[0]), args[1]; S, long, steps, seeds = map(int, args[2:6]); C = len(w); off = [int(x) for x in args[6].split(',')] if args[6:] else [0] * S; here = os.path.dirname(os.path.abspath(__file__))
later = lambda k: w[-(k % C):] + w[:-(k % C)] if k % C else w
E = [later(t) for t in range(0, C, 2)]; E = list(dict.fromkeys(E)) if len(set(E)) > 2 else E; chain = [(i, s, later(off[s] - 2 * i)) for i in range(1, long + 1) for s in range(S)]; n = len(E); words = E + [x[2] for x in chain]; at = {(i, s): n + k for k, (i, s, _) in enumerate(chain)}
free = subprocess.run([exe, 'free', *E], capture_output=True, text=True).stdout.splitlines(); lines = [f'word {x}' for x in words] + [l for l in free if l.startswith('arrow')]
for i, s, x in chain:
    who = [at[i - 1, s]] if only and i > 1 else [e for e in range(n) if E[e] == later(off[s] - 2 * i + 2)] if only else list(range(n)) + [at[j, r] for j in range(1, i) for r in range(S)]
    lines += [f'arrow {at[i, s]} pull {y}' for y in who]
path = os.path.join(here, 'out', f'str{S}_{w}_{"next" if only else "any"}_{"_".join(map(str, off))}'); open(path + '.t', 'w').write('\n'.join(lines) + '\n'); mid = []
for seed in range(1, seeds + 1):
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(seed), '-o', f'{path}_{seed}.flyer'], capture_output=True, text=True); r = re.search(r'loads \[(.*?)\]', said.stdout)
    if not r or '(0 problems)' not in said.stdout: print('   not built:', (said.stdout + said.stderr).strip()[-150:]); continue
    l = [int(x) for x in r[1].split(',')]; rows = [[l[at[i, s]] for i in range(1, long + 1)] for s in range(S)]; back = [x for row in rows for x in row[long // 2:-1]]; mid.append(st.median(back)); print('   ', ' | '.join(' '.join(map(str, row)) for row in rows), '| engine PL', max(l[:n]), flush=True)
print(f'{10 * w.count("1") / C:.2f} bps {w} {S} strands {off}, {"only the next one" if only else "any one in front"} pulls: back load {sorted(mid)}', flush=True)
