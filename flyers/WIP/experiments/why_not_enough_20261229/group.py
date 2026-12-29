"""Can a segment get lighter together with its partners, and is the rest of the flyer in the way? group.py EXE FLYERS(made, bank) SEEDS STEPS [HEAT]: a test builder (branch night-hints, GROUP_SHOW) works on one part of finished flyers only.
Part: one heavy segment with all pistons that move it or that it moves, or that with all its partners, theirs (GROUP_RINGS=0/1/2)... stay: goes on from what is there; anew: takes the part out first; free: nothing of the rest is in the way. The lightest of 2 tries each.
Lines go to out/group_FLYERS_STEPS_HEAT.jsonl; energies are shares of that of the whole flyer."""
import json, math, os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare
exe, which, seeds, steps = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]; heat = sys.argv[5] if len(sys.argv) > 5 else '0.1'
names = compare.BANK['tune'].split() + compare.BANK['held'].split(); ways = ['stay', 'anew', 'free_stay', 'free_anew']
def start(n, s): return compare.bank(n) if which == 'bank' else f'out/made/{n}_1.0_{s}.flyer'
def one(job):
    n, s = job; said = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--from', start(n, s), '--steps', '10', '--seed', str(s)], capture_output=True, text=True, env=dict(os.environ, GROUP_SHOW=steps, GROUP_HEAT=heat))
    rows = [dict(json.loads(l), graph=n, seed=s) for l in said.stdout.splitlines() if l.startswith('{"')]
    if not rows: print('NOTHING', n, s, said.stdout[-300:], said.stderr[-600:])
    return rows
jobs = [(n, s) for s in range(1, seeds + 1) for n in names if os.path.exists(start(n, s))]
with ThreadPoolExecutor(6) as pool: rows = [r for rs in pool.map(one, jobs) for r in rs]
with open(f'out/group_{which}_{steps}_{heat}_{os.environ.get("GROUP_RINGS", "0+1").replace("/", "+")}.jsonl', 'w') as f: f.writelines(json.dumps(r) + '\n' for r in rows)
for rings in sorted({r['rings'] for r in rows}):
    q = [r for r in rows if r['rings'] == rings]
    print(f"\n{which}, {steps} steps, heat {heat}: a segment with {rings} rings of partners, {len(q)} parts, middle {st.median(r['group'] for r in q)} of {st.median(r['segments'] for r in q)} segments, {st.median(r['pistons'] for r in q)} of {st.median(r['of'] for r in q)} pistons")
    for w in ways:
        v = [r[w] for r in q if r[w]]; # 1.5 times the energy is one block more on every segment
        print(f"  {w:10} lighter {100 * sum(x < 1 - 1e-4 for x in v) / len(q):3.0f}%  energy middle {st.median(v):.3f}  lightest tenth {sorted(v)[len(v) // 10]:.3f}  gain when lighter kept {st.mean([max(0, 1 - x) for x in v]):.4f}  failed {len(q) - len(v)}")
