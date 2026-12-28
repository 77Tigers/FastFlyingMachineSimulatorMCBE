"""Which segments to free for the solver: sets.py EXE FLYER PL MORE  Every segment above PL with up to MORE others that hang together by arrows with it, the small sets first, one per line."""
import itertools, json, os, subprocess, sys
text = subprocess.run([os.path.abspath(sys.argv[1]), 'timing', sys.argv[2]], capture_output=True, text=True).stdout.splitlines(); loads = json.loads(text[0][6:]); near = [set() for _ in loads]
for p in map(str.split, text):
    if p[0] == 'arrow': near[int(p[1])].add(int(p[3])); near[int(p[3])].add(int(p[1]))
sets = {(h,) for h, l in enumerate(loads) if l > int(sys.argv[3])}; done = []
for _ in range(int(sys.argv[4]) + 1):
    done += sorted(sets); sets = {tuple(sorted({*s, n})) for s in sets for i in s for n in near[i] - set(s)}
print(' '.join(','.join(map(str, s)) for s in done))
