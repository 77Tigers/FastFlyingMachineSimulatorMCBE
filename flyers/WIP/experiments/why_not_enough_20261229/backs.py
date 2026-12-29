"""What do the segments of the back consist of, in the good PL14 flyer and in long builds (out/hard, 4 x the steps, and 128 x)? Glue that a piston or power block needs, other glue, power blocks, pistons that ride along; and per segment how pistons share."""
import glob, json, os, statistics as st, subprocess, sys, collections
import compare, letters
n = 'pl14_twenty_one_segments_333'; files = glob.glob(f'out/hard/{n}_-_*.flyer') + glob.glob(f'out/long/{n}_128_*.flyer')
def parts(f): return json.loads(subprocess.run([os.path.abspath('out/dear.exe'), 'parts', compare.timing(n), f], capture_output=True, text=True).stdout.splitlines()[0])
def share(f):
    said = subprocess.run([os.path.abspath('out/dear.exe'), 'build', '--timing', compare.timing(n), '--steps', '15000', '--builders', '1'], capture_output=True, text=True, env=dict(os.environ, HINT=os.path.abspath(f), HINT_KIND='place', SHOW='5')).stdout.splitlines()
    P = [json.loads(l[2:]) for l in said if l[:2] == 'P ']; core = set(range(12)) - {1, 8, 10}; out = {}
    cell = lambda p, r: tuple(a + b for a, b in zip(p['at'], r))
    for name, some in (('back', [p for p in P if p['to'] in core and p['from'] in core]), ('chains', [p for p in P if p['to'] not in core and p['from'] not in core])):
        if not some: return None
        needs = collections.Counter((q[0], cell(p, q[1:])) for p in some for q in p['needs']); power = collections.Counter(p['power'] for p in some); arrows = collections.defaultdict(set)
        for p in some: arrows[p['power']].add((p['to'], p['from'], p['pull']))
        glue = collections.defaultdict(set)
        for p in some:
            for q in p['needs']: glue[q[0], cell(p, q[1:])].add((p['to'], p['from'], p['pull']))
        out[name] = dict(pistons=len(some), per_power=len(some) / len(power), needed_glue_per_piston=len(needs) / len(some), glue_for_several_arrows=sum(len(v) > 1 for v in glue.values()) / len(glue), power_for_several_arrows=sum(len(v) > 1 for v in arrows.values()) / len(arrows))
    return out
good = parts(compare.bank(n)); built = [parts(f) for f in files]; L = letters.name
print(len(files), 'builds; per segment good | mean of built: needed glue, other glue, power, pistons')
for c in 'ABCDEFGHI':
    s = next(k for k, v in L.items() if v == c); print(c, good[s], sum(good[s]), '|', [round(st.mean(b[s][k] for b in built), 1) for k in range(4)], round(st.mean(sum(b[s]) for b in built), 1))
back = [s for s in L if L[s] in 'ABCDEFGHI']; chain = [s for s in L if s not in back]
for name, some in (('back', back), ('chains', chain)): print(name, 'sum good', [sum(good[s][k] for s in some) for k in range(4)], 'built', [round(st.mean(sum(b[s][k] for s in some) for b in built), 1) for k in range(4)])
g = share(compare.bank(n)); b = [x for x in map(share, files) if x]
for name in ('back', 'chains'): print(name, {k: (round(g[name][k], 2), round(st.mean(x[name][k] for x in b), 2), f"{sum(x[name][k] < g[name][k] - 1e-9 for x in b)} below, {sum(x[name][k] > g[name][k] + 1e-9 for x in b)} above") for k in g[name]})
