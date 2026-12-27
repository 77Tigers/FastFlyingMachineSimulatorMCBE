"""The best fronts of out/tips.jsonl for longer: tips_on.py BEST STEPS HEAT HOT SEEDS [FIRST]"""
import sys, collections; from concurrent.futures import ThreadPoolExecutor; from pieces import *
best, steps, heat, hot, seeds = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); LAB = os.path.join(ROOT, 'target', 'release', 'gc-lab16.exe'); rows = [json.loads(l) for l in open('out/tips.jsonl')]; key = lambda r: (max(r['front']), sum(max(0, x - 5) for x in r['front']))
rows = sorted((r for r in rows if r['loads'] and 'file' not in r and r.get('seed') != 3), key=key)[:best]
def one(j):
    r, s = j; f = f"out/tips/{r['seed']}_{r['i']}"; names = [(0, i) for i in range(1, 10)] + [(1, i) for i in range(1, 9)] + [(0, 0)]; field = ','.join('1' if i <= hot or i >= 7 else '0' for _, i in names); o = f'{f}_on{steps}_{hot}_{s}.flyer'
    d = subprocess.run([LAB, 'lab', f + '.t', f + '.flyer', '--phases', f'{steps}:{heat}:0:{field}', '--hold', '5', '--shift', '20', '--seed', str(s), '-o', o], capture_output=True, text=True).stdout
    if d.startswith('{'): l = dict(zip(names, json.loads(d)['best'])); return dict(r, file=o, steps=steps, front=[l[0, 0]] + [l[k, i] for i in range(1, 7) for k in (0, 1)], loads=list(l.values()))
with ThreadPoolExecutor(8) as p: got = [r for r in p.map(one, [(r, 90 + s) for r in rows for s in range(seeds)]) if r]
open('out/tips.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); print(sorted(collections.Counter(max(r['front']) for r in got).items()))
for r in sorted(got, key=key)[:6]: print(r['file'], r['turn'], r['at'], r['front'], r['loads'][:9][::-1][:4], r['loads'][9:17][::-1][:4], max(r['loads']))
