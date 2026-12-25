"""What do the loops of pushes of a flyer weigh, per lap of 12 ticks (three segments that push each other)? loops.py EXE FLYER..  PL14 allows 42. A loop of 6 has two laps."""
import json, os, subprocess, sys
for f in sys.argv[2:]:
    text = subprocess.run([os.path.abspath(sys.argv[1]), 'timing', f], capture_output=True, text=True).stdout.splitlines(); loads = json.loads(text[0][6:]); n = len(loads)
    arrows = [(int(p[3]), int(p[1]), p[2], int(p[4])) for p in map(str.split, text) if p[0] == 'arrow']; out = [{d for s, d, k, _ in arrows if s == i and k == 'push'} for i in range(n)]; loops = set()
    def walk(path):
        for d in out[path[-1]]:
            if d == path[0]: loops.add(tuple(path))
            elif d > path[0] and d not in path and len(path) < 12: walk(path + [d])
    for i in range(n): walk([i])
    gives = lambda i: sum(m for s, _, _, m in arrows if s == i)
    print(os.path.basename(f), 'all', sum(loads), 'of', 14 * n)
    for l in sorted(loops, key=len)[:6]: print(f'   {len(l)} segments, {sum(loads[i] for i in l) * 3 / len(l):.1f} per lap:', ' '.join(f'{loads[i]}' for i in l), '| moves they make:', ' '.join(str(gives(i)) for i in l), f'= {sum(map(gives, l)) * 3 / len(l):.1f} per lap')
