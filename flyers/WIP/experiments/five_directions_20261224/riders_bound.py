"""How evenly can a graph spread its pistons, geometry left out? riders_bound.py EXE TIMING|FLYER..   Every piston rides, at each of its moves, with its victim or its source if one of them moves then,
else with anyone who does. The solver chooses the ways of the pistons and who carries them, so that the largest number of pistons on one segment in one move is as small as possible; then the total of
those largest numbers. A flyer can do no better, unless a third segment carries a piston that two others could."""
import sys, re, subprocess, collections, functools
from ortools.sat.python import cp_model
exe = sys.argv[1]
def read(f):
    t = open(f).read() if f.endswith('.t') else subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout
    return re.findall(r'^word (\d+)', t, re.M), [(int(v), k, int(s), int(c)) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', t, re.M)]
@functools.lru_cache(None)
def ways(words):
    """Per victim, tick and kind: the sets of ticks at which a piston moves that does that."""
    out = collections.defaultdict(set)
    for l in subprocess.run([exe, 'behaviours', *words], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'(\d+) +(\d+) (push|pull): fires .*, moves (\d+)$', l)
        if m and ' and ' not in l: out[int(m[1]), int(m[2]), m[3]].add(frozenset(i for i, b in enumerate(m[4]) if b == '1'))
    return out
def bound(words, arrows, seconds=10):
    kinds = tuple(sorted(set(words))); at = ways(kinds); goes = [{t for t, b in enumerate(w) if b == '1'} for w in words]; n = len(words)
    M = cp_model.CpModel(); load = collections.defaultdict(list); use = collections.defaultdict(list); count = collections.defaultdict(list)
    for a, (v, k, x, c) in enumerate(arrows):
        for t in goes[v]:
            for T in at[kinds.index(words[v]), t, k]:
                # the source brings it: it has to carry it at some time
                if not any(q in goes[x] for q in T): continue
                b = M.new_bool_var(''); use[v, t].append(b); count[a].append(b); mine = []
                for q in T:
                    by = [s for s in (v, x) if q in goes[s]] or [s for s in range(n) if q in goes[s]]
                    if not by: M.add(b == 0); continue
                    vs = [M.new_bool_var('') for _ in by]; M.add(sum(vs) == b)
                    for s, r in zip(by, vs):
                        load[s, q].append(r)
                        if s == x: mine.append(r)
                M.add(sum(mine) >= 1).only_enforce_if(b)
    for v in range(n):
        for t in goes[v]: M.add(sum(use[v, t]) == 1)
    for a, (*_, c) in enumerate(arrows): M.add(sum(count[a]) == c)
    top = [M.new_int_var(0, 20, '') for _ in range(n)]; most = M.new_int_var(0, 20, '')
    for (s, q), r in load.items(): M.add(top[s] >= sum(r))
    M.add_max_equality(most, top); M.minimize(100 * most + sum(top)); S = cp_model.CpSolver(); S.parameters.max_time_in_seconds = seconds; S.parameters.num_workers = 4
    if S.solve(M) not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    return [S.value(t) for t in top]
if __name__ == '__main__':
    for f in sys.argv[2:]:
        words, arrows = read(f); got = bound(words, arrows)
        have = [int(x) for x in re.findall(r'\+ (\d+) pistons', subprocess.run([exe, 'pistons', f], capture_output=True, text=True).stdout)] if f.endswith('.flyer') else ''
        print(f.split('/')[-1], 'at least', got, 'sum', got and sum(got), 'has', have, sum(have) if have else '')
