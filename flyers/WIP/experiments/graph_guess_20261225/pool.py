"""What a pool of lighten.py has: pool.py OUT [N]: per flyer that it began with the lightest loads and how many states"""
import sys, json, glob, os, collections
T = collections.defaultdict(list)
for f in glob.glob(sys.argv[1] + '/*.json'):
    try: d = json.load(open(f))
    except ValueError: continue
    T[os.path.basename(d['file'])[:-6]].append((sum(max(0, x - 14) for x in d['loads']), sum(d['loads']), d['loads'], os.path.basename(f)))
for k, v in sorted(T.items(), key=lambda k: min(k[1])): m = min(v); print(m[0], m[2], m[1], f'{len(v)} states, {sum(x[0] == m[0] for x in v)} so good', k[-34:], m[3])
