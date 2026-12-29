"""Is the back hard by itself? seed_only.py EXE FLYER FIRST SEEDS JOBS STEPS..: only the first stage of crystal.py, the FIRST segments closest to the back with everybody who moves them moved from outside, with so many STEPS in all. For comparison the loads of the same segments in FLYER."""
import concurrent.futures, os, sys
arg = sys.argv; first, seeds, jobs, budgets = int(arg[3]), int(arg[4]), int(arg[5]), list(map(int, arg[6:]))
sys.argv = [arg[0], arg[1], arg[2], arg[3], '1', '1', '1', '1']; sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import crystal; from crystal import next_step
real = crystal.order[:first]; text, names = crystal.piece(real); level = lambda l: round(next_step.level(l), 2)
print(f'{first} segments and {len(names) - first} outside; in the flyer that exists they are at', level([crystal.loads[v] for v in real]), [crystal.loads[v] for v in real], flush=True)
with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
    for steps in budgets:
        some = [l[:first] for l, _ in pool.map(lambda s: crystal.run(text, steps, s // 2 * 8 + 2 + s % 2, f'{crystal.out}/seed_{first}_{steps}_{s}'), range(seeds)) if l]
        y = sorted(map(level, some)); print(f'{steps} steps: middle {y[len(y) // 2]}', y, '| lightest of each segment', [min(l[i] for l in some) for i in range(first)], flush=True)
