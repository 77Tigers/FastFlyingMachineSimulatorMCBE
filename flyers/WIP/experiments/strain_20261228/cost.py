"""What it costs to ask the estimate about designs and about children, one after the other in one program: cost.py MOVES/CYCLE"""
import os, random, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs
EXE = os.path.join(ROOT, 'target/release/graph-construct.exe'); S = graphs.Space(EXE, *map(int, sys.argv[1].split('/'))); rng = random.Random(3); end = time.time() + 40
def ask(what, make):
    took, bred = [], None
    while len(took) < 60 and time.time() < end:
        i = make()
        if not i: continue
        g = S.graph(i); t = time.time(); graphs.estimate(EXE, g); took.append(time.time() - t)
    print(sys.argv[1], what, len(took), 'asked, seconds each, first 10', round(sum(took[:10]) / 10, 3), 'last 10', round(sum(took[-10:]) / 10, 3), 'middle', round(sorted(took)[len(took) // 2], 4), flush=True)
t = time.time(); d = [x for x in (S.design(20, rng) for _ in range(100)) if x]; print('100 designs made in', round(time.time() - t, 2))
it = iter(sorted(d, key=lambda d: d[1])); best = min(d, key=lambda d: d[1])[0]
ask('children', lambda: S.child(best, rng, None)); ask('designs', lambda: next(it)[0])
