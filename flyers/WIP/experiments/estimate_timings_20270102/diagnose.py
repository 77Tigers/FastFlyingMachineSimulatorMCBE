"""What the segments of built flyers consist of, next to what the estimate says: diagnose.py EXE LOG..   Only the timings for fitting. Differences per timing (built - estimate), and does the estimate keep the words that it was given?"""
import collections, json, os, statistics as st, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs
import judge
exe = os.path.abspath(sys.argv[1]); rows = [(f, r, y) for f in sys.argv[2:] for r, y in judge.read([f])]
def one(x):
    f, r, y = x; g = graphs.parse(r['text']); said = graphs.estimate(exe, g); path = f'{os.path.dirname(f)}/flyers/{r["seed"]}'
    with tempfile.NamedTemporaryFile('w', suffix='.t', delete=False) as t: t.write(r['text'])
    got = subprocess.run([exe, 'parts', t.name, path + '.flyer'], capture_output=True, text=True).stdout; os.remove(t.name)
    return r, y, said, json.loads(got) if got else None
with ThreadPoolExecutor(4) as pool: all_ = list(pool.map(one, rows))
json.dump([(r, y, s, p) for r, y, s, p in all_], open('out/diagnosed.json', 'w'))
by = collections.defaultdict(list)
for r, y, s, p in all_: by[r['name']].append((r, y, s, p))
print(f"{'timing':10}   n  no-estimate no-parts other-words | built minus estimate per segment: glue power pistons | built: needed other power pistons")
for name, l in sorted(by.items()):
    ok = [(r, s, p) for r, y, s, p in l if s and p and s['parts']]; d = collections.defaultdict(list); other = 0
    for r, s, p in ok:
        t = s['timing'].get('text', ''); other += t != '' and graphs.parse(t)[0] != graphs.parse(r['text'])[0]
        for e, b in zip(s['parts'], p):
            d['glue'].append(b[0] + b[1] - e['glue']); d['power'].append(b[2] - e['redstone'] - e['power']); d['pistons'].append(b[3] - e['pistons'])
            for k, what in enumerate(('need', 'rest', 'pow', 'pis')): d[what].append(b[k])
    if d: print(f"{name:10} {len(l):3}  {sum(not s or s['burden'] is None for _, _, s, _ in l):3} {sum(not p for *_, p in l):3} {other:3}  | " + ' '.join(f'{st.mean(d[k]):+5.2f}' for k in ('glue', 'power', 'pistons')) + ' | ' + ' '.join(f'{st.mean(d[k]):5.2f}' for k in ('need', 'rest', 'pow', 'pis')))
