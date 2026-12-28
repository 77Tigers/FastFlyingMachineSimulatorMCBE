"""How light can one kind of segment get? press.py EXE FLYER STEPS SEEDS EXTRA[,EXTRA..] [JOBS]: builds the graph of a flyer again while its segments that are only pulled count EXTRA blocks more than they weigh, so that the builder has to make those lighter and the others may be heavier. Prints what they really weigh, and the others. Logs to out/press.jsonl."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
exe, flyer, steps, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:5]); jobs = int(sys.argv[6]) if len(sys.argv) > 6 else 4; words, arrows = g = screen.read(exe, flyer); roots = [s for s in range(len(words)) if not any(v == s and k == 'push' for v, k, _ in arrows)]
def one(job):
    extra, seed = job; f = os.path.join(here, 'out', f'press_{os.path.basename(flyer)[:-6]}_{extra}_{seed}_{steps}'); open(f + '.t', 'w').write(screen.text(g) + ''.join(f'extra {r} {extra}\n' for r in roots if extra))
    subprocess.run([exe, 'build', '--timing', f + '.t', '--steps', str(steps * len(words) // 10), '--seed', str(seed), '-o', f + '.flyer'], capture_output=True, text=True)
    if not os.path.exists(f + '.flyer'): return extra, seed, None, None
    w, a = screen.read(exe, f + '.flyer'); back = [s for s in range(len(w)) if not any(v == s and k == 'push' for v, k, _ in a)]; l = [int(x) for x in re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'timing', f + '.flyer'], capture_output=True, text=True).stdout)[1].split(',')]
    open(os.path.join(here, 'out', 'press.jsonl'), 'a').write(json.dumps(dict(name=f'press {extra}', moves=words[0].count('1'), cycle=len(words[0]), seed=seed, steps=steps, loads=l, text=screen.text((w, a)), flyer=os.path.basename(f) + '.flyer')) + '\n')
    return extra, seed, [l[s] for s in back], sorted((x for s, x in enumerate(l) if s not in back), reverse=True)
with ThreadPoolExecutor(jobs) as pool:
    for extra, seed, back, rest in pool.map(one, [(int(e), s) for e in sys.argv[5].split(',') for s in range(1, seeds + 1)]): print(f'{extra} more, seed {seed}: only pulled {back}, others', *(rest or ['nothing built']), flush=True)
