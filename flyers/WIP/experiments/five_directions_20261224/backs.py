"""The very back of flyers at 3.33 bps: backs.py EXE FLYER..   Per flyer the segment that reaches furthest back over a whole cycle, how many of its moves are pulls, and what
it and those that move it weigh, as blocks + pistons. Sorted by the pulls."""
import sys, subprocess, json, re, collections
from concurrent.futures import ThreadPoolExecutor
exe = sys.argv[1]
def run(*a): return subprocess.run([exe, *a], capture_output=True, text=True).stdout
def look(f):
    t = run('timing', f); words = re.findall(r'^word (\d+)', t, re.M)
    if not words or 3 * words[0].count('1') != len(words[0]): return
    arrows = [(int(v), k, int(s), int(c)) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', t, re.M)]
    p = run('pistons', f); own = {}; low = {}
    for s, load, glue, power, pis, cells in re.findall(r'segment (\d+): load (\d+) = (\d+) glue \+ (\d+) power \+ (\d+) pistons.*\n.*cells \[(.*)\]', p):
        s = int(s); own[s] = (int(glue) + int(power), int(pis))
        w = words[s]; c = len(w); made = [w[:k].count('1') for k in range(c)]
        # x at tick 0 plus how far it is on average over the cycle, compared with even speed
        low[s] = min(int(x) for x in re.findall(r'\(\w+, (-?\d+),', cells)) + sum(made) / c
    if not low or len(low) != len(words): return
    back = min(low, key=low.get); by = [(k, s, c) for v, k, s, c in arrows if v == back]
    pulls = sum(c for k, s, c in by if k == 'pull') * 4 // max(1, words[0].count('1'))
    text = lambda s: f'{own[s][0]}+{own[s][1]}={sum(own[s])}'
    return pulls, max(map(sum, own.values())), f.split('/')[-1][:-6], len(words), text(back), ' '.join(f'{k} {c}: {text(s)}' + (' (also behind)' if low[s] - low[back] < 1 else '') for k, s, c in by)
with ThreadPoolExecutor(8) as pool: got = [g for g in pool.map(look, sys.argv[2:]) if g]
for g in sorted(got): print(*g, sep=' | ')
