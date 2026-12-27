"""The same flyer with a longer middle: longer.py FLYER MOVES LENGTH FROM PERIOD TIMES BEFORE SEEDS OUT
FLYER comes from merge.py: two chains of LENGTH segments, a tip, a back. The PERIOD segments of each chain from number FROM on (0 is at the back) are put in TIMES more times; the builder makes the back and the first BEFORE segments anew."""
import json, re, subprocess, sys, chain, tip
sys.path.insert(0, chain.R + '/tools'); import exact_layout as X
flyer, (moves, length, start, period, times, before, seeds), out = sys.argv[1], map(int, sys.argv[2:9]), sys.argv[9]
w = json.loads(subprocess.run([chain.EXE, 'world', flyer], capture_output=True, text=True).stdout); n = len(w['segments']); said = subprocess.run([chain.EXE, 'timing', flyer], capture_output=True, text=True).stdout; loads = eval(re.search(r'loads (\[.*?\])', said)[1])
dots = re.findall(r'^dot (.*)$', said, re.M); by, pulls = {}, {}
for v, way, s, k in re.findall(r'arrow (\d+) (\w+) (\d+) (\d+)', said):
    for s in dots[int(s) - n].split() if int(s) >= n else [s]: (by if way == 'push' else pulls).setdefault(int(v), set()).add(int(s))
end = next(v for v in range(n) if v not in pulls and len(by.get(v, ())) == 2 and all(v in pulls.get(s, ()) for s in by[v])); lines = []
for s in sorted(by[end]):
    line = [s]
    while len(line) < length: line.append(next(iter(by[line[-1]])))
    lines.append(line[::-1])
print('chains', [[loads[s] for s in l] for l in lines], 'tip', loads[end])
place = {s: (k, i) for k, l in enumerate(lines) for i, s in enumerate(l)}; place[end] = (2, 0); long = length + period * times; made, b, chains, last = tip.text(moves, long, 60); own = [l.split()[1] for l in made.splitlines() if l.startswith('word')]; c = w['c']; open(out + '.t', 'w').write(made)
cells = {}
for s, kind, y, z, x in w['cells']: cells.setdefault(s, []).append((kind, y, z, x))
middle = lambda s: [sum(p[1 + k] for p in cells[s] if p[0] == 'Glue') / sum(p[0] == 'Glue' for p in cells[s]) for k in range(3)]
step = [[round(q - p) for p, q in zip(middle(l[start]), middle(l[start + period]))] for l in lines]; print('one period is', step)
new = lambda k, i: last if k == 2 else chains[k][1 + i]; out_cells, out_pistons, words = [], [], {}
def copy(s, k, i, d):
    words[new(k, i)] = (w['segments'][s], w['slime'][s]); go = lambda at: [int(at[j]) + d[j] for j in range(3)]
    def name(o):
        if o not in place: return []
        kk, ii = place[o]; ii += (i - place[s][1]) if kk == k and k < 2 else (long - length if kk < 2 else 0); return [new(kk, ii)] if kk == 2 or before <= ii < long else []
    for kind, *at in cells[s]: out_cells.append((new(k, i), kind, *go(at)))
    for q, at in zip(w['pistons'], w['at']):
        if q['victim'] == s: q = json.loads(json.dumps(q)); q['victim'] = new(k, i); [r.update(carry=[[any_, [t for o in who for t in name(o)]] for any_, who in r['carry']]) for r in q['roles']]; out_pistons.append((q, go(at)))
for k, line in enumerate(lines):
    for i in range(before, long):
        if i >= start + period * times: copy(line[i - period * times], k, i, (0, 0, 0))
        else: back = -(-(start + period * times - i) // period); copy(line[i - period * times + period * back], k, i, [-back * v for v in step[k]])
copy(end, 2, 0, (0, 0, 0)); any_ = next(iter(words)); turn = next(t for t in range(c) if all(sorted((x + t) % c for x in on) == [x for x in range(c) if own[s][x] == '1'] for s, (on, _) in words.items()))
word = lambda s: words[s] if s in words else (sorted((x - turn) % c for x in range(c) if own[s][x] == '1'), True)
def text(): return '\n'.join([*(f"word {''.join('1' if x in word(s)[0] else '0' for x in range(c))} {'slime' if word(s)[1] else 'honey'}" for s in range(len(own))), X.text(dict(cells=out_cells, pistons=out_pistons))])
while True:
    open(out + '.txt', 'w').write(text()); said = subprocess.run([chain.EXE, 'arrange', '-', out + '.txt', out + '_part.flyer'], capture_output=True, text=True).stdout; bad = {int(x) for x in re.findall(r'^ +piston (\d+) at', said, re.M)}
    if not bad: break
    print('left out at the ends:', len(bad)); out_pistons = [p for i, p in enumerate(out_pistons) if i not in bad]
for seed in range(1, seeds + 1):
    said = subprocess.run([chain.EXE, 'build', '--timing', out + '.t', '--from', out + '.txt', '--steps', '1', '--builders', '1', '--seed', str(seed), '-o', f'{out}_{seed}.flyer'], capture_output=True, text=True).stdout; m = re.search(r'loads \[([\d, ]+)\]', said)
    if not m: print(said[-200:]); continue
    l = list(map(int, m[1].split(', '))); part = [[l[s] for s in chains[k][1 + before:]] for k in range(2)]; print(seed, 'above', moves + 3, 'at', [[before + i for i, x in enumerate(q) if x > moves + 3] for q in part], 'of', long, 'tip', l[last], 'most', max(max(q) for q in part), 'segments', sum(map(len, part)), 'verdict', 'flies' if '(0 problems)' in said else said[-100:], flush=True)
