"""Is the best place for a piston taken, and what would it gain to push out what is there? eject.py EXE FLYERS(made, bank) SEEDS TURNS: a test builder (branch night-hints, EJECT_SHOW) looks at every piston of finished flyers, and then
compares ordinary `replace` with one that pushes out. Lines go to out/eject_FLYERS.jsonl. Energies are shares of that of the flyer itself."""
import json, os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare
exe, which, seeds, turns = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]
names = compare.BANK['tune'].split() + compare.BANK['held'].split()
def start(n, s): return compare.bank(n) if which == 'bank' else f'out/made/{n}_1.0_{s}.flyer'
def one(job):
    n, s = job; said = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--from', start(n, s), '--steps', '10', '--seed', str(s)], capture_output=True, text=True, env=dict(os.environ, EJECT_SHOW=turns))
    rows = [dict(json.loads(l), graph=n, seed=s) for l in said.stdout.splitlines() if l.startswith('{"')]
    if not rows: print('NOTHING', n, s, said.stdout[-300:], said.stderr[-300:])
    return rows
jobs = [(n, s) for n in names for s in range(1, seeds + 1) if os.path.exists(start(n, s))]
with ThreadPoolExecutor(6) as pool: rows = [r for rs in pool.map(one, jobs) for r in rs]
with open(f'out/eject_{which}.jsonl', 'w') as f: f.writelines(json.dumps(r) + '\n' for r in rows)
p = [r for r in rows if 'piston' in r]; both = [r for r in p if r['usual'] and r['best']]; e = 1e-4
share = lambda some, of: f'{len(some)} of {len(of)} ({100 * len(some) / max(1, len(of)):.0f}%)'
taken = [r for r in both if r['best'] < r['usual'] - e]
print('pistons', len(p), 'flyers', len(jobs)); print('a better place is taken:', share(taken, both))
if taken: print('  how much lighter, middle:', f"{st.median(r['usual'] - r['best'] for r in taken):.4f}")
print('  better than where it was:', share([r for r in both if r['best'] < 1 - e], both))
could = [r for r in taken if r['hoped']]; print('  can be pushed in at all:', share(could, taken))
for k in range(6): print(f'    {k} pistons in the way:', share([r for r in could if (r['out'] == k if k < 5 else r['out'] >= 5)], could))
print('  still better if they cost the same elsewhere:', share([r for r in could if r['hoped'] < 1 - e], could))
print('  lighter flyer after putting them back:', share([r for r in could if r['back'] and r['back'] < 1 - e], could))
print('  (just taking it out and putting it back:', share([r for r in p if r['usual'] and r['usual'] < 1 - e], p) + ')')
for name in ('replace', 'push'):
    q = [r for r in rows if r.get('squeezer') == name]; tot = lambda k: sum(r[k] for r in q)
    print(f"{name}: turns {tot('turns')} steps {tot('steps')} seconds {tot('seconds'):.1f} better {tot('better')} per 10000 steps {1e4 * tot('better') / tot('steps'):.2f} per second {tot('better') / tot('seconds'):.2f}; gain per 10000 steps {1e4 * tot('gain') / tot('steps'):.4f}; pushes in {tot('pushes')} turns; near {tot('near')}; segments changed per turn that worked {tot('segments')}")
for whole in (False, True):
    q = [r for r in rows if r.get('whole') is whole]; both = [r for r in q if r['usual'] and r['best']]
    print('all pistons that move one segment:' if whole else '2 to 6 pistons close together:', len(q), 'times')
    for k in ('usual', 'best'): print(f"  {'nothing of others in the way' if k == 'best' else 'around what is there       '}: no place at all {sum(not r[k] for r in q)}, lighter flyer {share([r for r in both if r[k] < 1 - e], both)}, middle energy {st.median(r[k] for r in both):.4f}, gain of those that are lighter {sum(max(0, 1 - r[k]) for r in both) / len(both):.5f} per time")
