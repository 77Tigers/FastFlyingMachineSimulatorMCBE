"""What does a pair cost in a flyer that is as light as we know? For every segment with any two others near it that both move at some tick: all three are free, too many for PL with any graph there, and when the first one has a pair on
the other two. cost.py FLYER PL JOBS SECONDS LIMIT [up]: up for flyers that go up"""
import sys, itertools, json, subprocess, random, time, mend
from concurrent.futures import ProcessPoolExecutor, as_completed
f, pl, jobs, seconds = sys.argv[1], *map(int, sys.argv[2:5]); end = time.time() + int(sys.argv[5] if len(sys.argv) > 5 else 600)
def one(v, a, b):
    if time.time() > end: return None
    name = f"out/pair_{f.split('/')[-1].split('.')[0][:14]}_{v}_{a}_{b}.json"; free = [v, a, b]
    y = mend.try_(f, free, pl, 2, seconds, 1, 'must', out=name, carriers={v: {a, b}}, up='up' in sys.argv); x = mend.try_(f, free, pl, 2, seconds, 1, False) if y[1] is not None else (0, None); return v, a, b, x[1], y[1], y[4]
if __name__ == '__main__':
    w = json.loads(subprocess.run([str(mend.ROOT / 'target/release/graph-construct.exe'), 'world', f], capture_output=True, text=True).stdout); near = mend.close(w, 1); on = [set(s) for s in w['segments']]
    jobs_ = [(v, a, b) for v in near for a, b in itertools.combinations(sorted(near[v]), 2) if on[a] & on[b]]; random.Random(1).shuffle(jobs_); print(len(jobs_), 'questions', flush=True); none = done = 0
    with ProcessPoolExecutor(jobs) as pool:
        for r in as_completed([pool.submit(one, *g) for g in jobs_]):
            x = r.result()
            if x is None: continue
            done += 1; none += 'INFEASIBLE' in x[5]
            if x[4] is not None: print('segment', x[0], 'carriers', x[1:3], 'too many without', x[3], 'with a pair', x[4], flush=True)
    print(done, 'asked,', none, 'impossible')
