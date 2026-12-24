"""How few blocks can the segments of a graph have, if only their places along x count? blocks_bound.py EXE TIMING|FLYER..
Every piston fixes how far the block that it moves is from the glue that carries it. In a loop those distances have to add up, and a segment has a block at every x between its first and its last one.
Lanes are left out: beside a piston there is room for anything, a block of glue carries up to four pistons beside it, and a block of power feeds up to four. So a flyer never has fewer blocks."""
import sys, re, os, subprocess, collections, tempfile
from ortools.sat.python import cp_model
exe = sys.argv[1] if len(sys.argv) > 1 else ''
NEAR = re.compile(r'Near \{ segment: (\d+), side: (\w+), dx: (-?\d+) \}'); LONG = 9
def text(f): return open(f).read() if f.endswith('.t') else subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout
def spots(timing):
    """Per victim and move: the arrow (kind, source), how far the contact is, how many blocks are between, the sets of glue that carry it and the segments whose power can feed it (and where)."""
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'a.t'); open(f, 'w').write('\n'.join(l for l in timing.splitlines() if l.startswith(('word', 'arrow', 'dot')))); said = subprocess.run([exe, 'spots', f], capture_output=True, text=True).stdout
    out, victim, moves = collections.defaultdict(list), None, {}
    lines = said.splitlines()
    for l in lines:
        if m := re.match(r'segment (\d+), moves', l): victim = int(m[1])
        elif m := re.match(r'  (\d+) \{([\d, ]*)\}: \[(.*)\]', l):
            if ',' not in m[2]:
                for i in m[3].split(','): moves[int(i)] = (victim, int(m[1]), int(m[2]))
    for k, l in enumerate(lines):
        m = re.match(r'(\d+): (push|pull) (\d+) fires .*, contact (-?\d+), covers (.*)$', l)
        if not m or int(m[1]) not in moves: continue
        covers = {frozenset((int(s), side == 'true', int(dx)) for s, side, dx in NEAR.findall(c)) for c in re.findall(r'\[((?:Near \{[^}]*\}(?:, )?)*)\]', m[5])}
        feeds = {(int(s), side == 'true', int(dx)) for s, side, dx in NEAR.findall(lines[k + 1])}
        v, arrow, t = moves[int(m[1])]; out[v, t].append((arrow, m[2], int(m[4]), covers, feeds))
    return out
def bound(timing, seconds=20, weights=None):
    words = re.findall(r'^word (\d+)', timing, re.M); arrows = collections.defaultdict(list)
    for v, c in re.findall(r'^arrow (\d+) \w+ \d+ (\d+)$', timing, re.M): arrows[int(v)].append(int(c))
    # spots numbers the arrows of a victim in the order of (source, pull): the order of `counts` in the plan
    order = collections.defaultdict(list)
    for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', timing, re.M): order[int(v)].append((int(s), k == 'pull', int(c)))
    M = cp_model.CpModel(); X = range(-LONG, LONG + 1); n = len(words); hits = collections.defaultdict(list); used = collections.defaultdict(list); feed = collections.defaultdict(list)
    for (v, t), some in spots(timing).items():
        chosen = []
        for arrow, kind, contact, covers, feeds in some:
            for x in range(-LONG + 2, LONG - 1):
                b = M.new_bool_var(''); chosen.append(b); used[v, arrow].append(b); hits[v, x + contact, kind].append(b)
                cs = [M.new_bool_var('') for _ in covers]; M.add(sum(cs) == b)
                for c, cover in zip(cs, covers):
                    for s, side, dx in cover:
                        if x + dx in X: hits[s, x + dx, 'side' if side else 'behind' if dx < 0 else 'front'].append(c)
                        else: M.add(c == 0)
                fs = [M.new_bool_var('') for _ in feeds]; M.add(sum(fs) == b)
                for f, (s, side, dx) in zip(fs, feeds):
                    if x + dx in X: feed[s, x + dx].append(f)
                    else: M.add(f == 0)
        M.add(sum(chosen) == 1)
    for v in order:
        for a, (_, _, c) in enumerate(sorted(order[v])): M.add(sum(used[v, a]) == c)
    size = []
    for s in range(n):
        cells = {x: M.new_int_var(0, 8, '') for x in X}; there = {x: M.new_bool_var('') for x in X}; begins = {x: M.new_bool_var('') for x in X}
        for x in X:
            for kind in ('push', 'pull', 'behind', 'front'): M.add(cells[x] >= sum(hits[s, x, kind]))
            M.add(4 * cells[x] >= sum(hits[s, x, 'side'])); M.add(cells[x] >= there[x]); M.add(cells[x] <= 8 * there[x])
            M.add(begins[x] >= there[x] - (there[x - 1] if x - 1 in X else 0))
        M.add(sum(begins.values()) <= 1); power = {x: M.new_int_var(0, 4, '') for x in X}
        for x in X: M.add(4 * power[x] >= sum(feed[s, x]))
        size.append(sum(cells.values()) + sum(power.values()))
    M.add(sum(hits[0, 0, 'push']) + sum(hits[0, 0, 'pull']) >= 1); M.minimize(sum(size)); S = cp_model.CpSolver(); S.parameters.max_time_in_seconds = seconds; S.parameters.num_workers = 4
    st = S.solve(M)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    return S.best_objective_bound, [S.value(x) for x in size], st == cp_model.OPTIMAL
if __name__ == '__main__':
    for f in sys.argv[2:]:
        got = bound(text(f)); have = [int(g) + int(p) for g, p in re.findall(r'= (\d+) glue \+ (\d+) power', subprocess.run([exe, 'pistons', f], capture_output=True, text=True).stdout)] if f.endswith('.flyer') else ''
        print(f.split('/')[-1], 'at least', got, 'has', have, sum(have) if have else '', flush=True)
