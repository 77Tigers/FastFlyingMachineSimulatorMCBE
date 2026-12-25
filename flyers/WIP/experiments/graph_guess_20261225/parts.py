"""What the segments of the loop weigh, block by block: parts.py FLYER..   per loop segment: load, reach, [needed glue, connecting glue, power, pistons that ride], who moves it, whom it moves."""
import sys, subprocess, bank, profiles, json, os, hunt
for f in sys.argv[1:]:
    w, a, _ = bank.graph(f); l, r = profiles.profile(f); t = subprocess.run([hunt.exe, 'timing', f], capture_output=True, text=True).stdout; p = f'out/parts{os.getpid()}.t'; open(p, 'w').write('\n'.join(x for x in t.splitlines() if not x.startswith('loads'))); m = json.loads(subprocess.run([hunt.exe, 'parts', p, f], capture_output=True, text=True).stdout.strip().splitlines()[-1]); os.remove(p)
    print('==', os.path.basename(f), l, hunt.short(w, a))
    for (s, v), x in sorted(r.items()): print(f'  {s} {hunt.F.NAMES[w[s]]} load {l[s]} reach {x:g}', m[s], 'moved by', *[f"{y}{'p' if k == 'push' else 'l'}{c}" for q, k, y, c in a if q == s], '| moves', *[f"{q}{'p' if k == 'push' else 'l'}{c}" for q, k, y, c in a if y == s])
