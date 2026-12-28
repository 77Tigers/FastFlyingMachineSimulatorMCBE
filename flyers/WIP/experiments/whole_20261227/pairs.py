"""pair.py for every place where the chains can begin: pairs.py LENGTH STEPS SEEDS   (back: the graph of bank/pl6/ring8_2p5). Prints the flyers with the fewest blocks above 6; all in out/pairs.jsonl."""
import sys; import pair; from paths import *
length, steps, seeds = map(int, sys.argv[1:4]); BACK = os.path.join(HERE, *3 * ['..'], 'bank', 'pl6', 'ring8_2p5.flyer')
def one(j):
    (s, t), seed = j; name = f'{HERE}/out/pair{length}_{s}_{t}'; open(name + '.t', 'w').write(pair.text(BACK, s, t, length)); return dict(name=os.path.basename(name), steps=steps, seed=seed, loads=build(name, steps, seed))
with ThreadPoolExecutor(8) as pool: got = list(pool.map(one, [(p, s) for s in range(1, seeds + 1) for p in ((0, 2), (1, 0), (1, 4), (2, 4), (3, 2), (3, 6), (4, 6), (5, 2), (5, 6), (6, 0), (6, 4), (7, 0))]))
open(HERE + '/out/pairs.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got)
for r in sorted((r for r in got if r['loads']), key=lambda r: (max(r['loads']), over(r['loads'], 6)))[:10]: l = r['loads']; print(r['name'], r['seed'], 'PL', max(l), 'back', l[:8], 'first', l[8], 'chains', l[9:9 + length], l[9 + length:-1], 'tip', l[-1], flush=True)
