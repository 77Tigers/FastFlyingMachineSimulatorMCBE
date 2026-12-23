"""How far a flyer is from push limit P. For segment s and its moves t = 1..m, with L_s(t) the blocks that it moves:
  y_s = sum_t (2^max(0, L_s(t) - P) - 1)    what it has too much
  x_s = 1/m sum_t 2^(L_s(t) - P)            how full it is: 1 if every move is at P
  K = (1 - rho) (I - rho W)^-1              the mean over its surroundings, W: the random walk on the carry graph
  S = sum_s y_s (K x)_s
S = 0 exactly if the flyer has PL <= P. Else a lighter segment counts by how close it is to one that is too heavy.
score.py EXE P FLYER..."""
import re, subprocess, sys
import numpy as np

def read(exe, file):
    """Per segment its loads per move, and the arrows (victim, source)."""
    run = lambda what: subprocess.run([exe, what, file], capture_output=True, text=True).stdout
    found = re.finditer(r'segment \d+: load \d+ = (\d+) glue \+ (\d+) power \+ \d+ pistons, per move \[(.*?)\]', run('pistons'))
    loads = [[int(m[1]) + int(m[2]) + int(r) for r in m[3].split(',')] for m in found]
    lines = [l.split() for l in run('timing').split('\n')]
    # A dot is a node past the segments: any of those on its line may bring the piston.
    bring = [[s] for s in range(len(loads))] + [[int(s) for s in l[1:]] for l in lines if l and l[0] == 'dot']
    return loads, [(int(l[1]), s) for l in lines if l and l[0] == 'arrow' for s in bring[int(l[3])]]

def score(loads, arrows, target, rho=.5):
    n, l = len(loads), np.array(loads, float) - target
    y, x, near = (2 ** np.maximum(0, l) - 1).sum(1), (2 ** l).mean(1), np.zeros((n, n))
    for v, s in arrows: near[v, s] = near[s, v] = 1
    around = (1 - rho) * np.linalg.solve(np.eye(n) - rho * near / near.sum(1, keepdims=True), x)
    return float(y @ around)

if __name__ == '__main__':
    exe, target, *files = sys.argv[1:]
    for f in files:
        loads, arrows = read(exe, f)
        if not loads: print(f, 'cannot be read'); continue
        most = [max(m) for m in loads]; t = most.index(max(most)); near = {a for p in arrows if t in p for a in p} - {t}
        print(f'{f[-28:]:28} n {len(most)} PL {max(most)} x{most.count(max(most))} mean {np.mean(most):.2f} S {score(loads, arrows, int(target)):.3f} heaviest {loads[t]} beside it {[loads[i] for i in near]}')
