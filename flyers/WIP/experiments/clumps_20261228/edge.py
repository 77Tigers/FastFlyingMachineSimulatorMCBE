"""Which edge of a clump is it that costs so much? edge.py EXE TILES PIECE SIZE OUT STEPS [SEEDS]: always the same SIZE places. The segments that miss a mover of the tiling are moved from outside, but: for "front" those that only miss pullers get other movers
from the clump, for "back" those that only miss pushers, for "one front" and "one back" only one of them. "none": all from outside. Built from the blocks of the tiling. Shows the loads of all that are moved from inside, by how far (arrows) they are from a repaired one."""
import json, os, subprocess, sys; from concurrent.futures import ThreadPoolExecutor; import clump, power
exe, tiles, piece, size, out, steps = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], int(sys.argv[6]); seeds = int(sys.argv[7]) if len(sys.argv) > 7 else 2
tile = json.loads([l for l in open(tiles) if l[0] == '{'][0]); tile['lamp'] = 3; sites = clump.places(tile, 4); m = tile['moves']; need = [(p['pull'], (*p['by']['to'], p['by']['x'], p['by']['lag'])) for p in tile['pistons']]; there = set(sites)
near = {v: {clump.beside(tile, v, w) for _, w in need} for v in sites}; back = {v: set() for v in sites}; [back[u].add(v) for v in sites for u in near[v] if u in there]
got = [(0, 0, 0, 0)]
while len(got) < size: inside = set(got); got.append(max((s for s in sites if s not in inside), key=lambda s: (len(near[s] & inside) + len(back[s] & inside), -abs(s[0]) - abs(s[1]))))
inside = set(got); miss = {v: {pull for pull, w in need if clump.beside(tile, v, w) not in inside} for v in got}; edge = {v for v in got if miss[v]}; front = [v for v in got if miss[v] == {True}]; behind = [v for v in got if miss[v] == {False}]
print(f'{size} places, {len(edge)} at the edge: {len(front)} miss only pulls, {len(behind)} only pushes', flush=True); lamps = [None if w == 'own' else w for w in power.which(exe, tile, piece)]
def run(job):
    name, repair = job; r = clump.solve(tile, lamps, size, 13, 4, 6, 10, 4, fixed=inside, given=edge - set(repair), free=repair)
    if 'text' not in r: return f'{name}: {r["status"]}'
    f = f'{out}_{name.replace(" ", "_")}'; open(f + '.t', 'w').write(r['text']); open(f + '.txt', 'w').write(clump.cut(tile, piece, r['places'])); far = {v: 0 for v in repair}; k = 0
    while any(v not in far for v in inside) and k < 9: k += 1; [far.setdefault(b, k) for a in [v for v in far if far[v] == k - 1] for b in (near[a] | back[a]) & inside]
    said = f"{name}: {len(repair)} repaired, on paper {r['over']} too many for 13, glue {r['glue']}"; best = None
    for seed in range(1, seeds + 1):
        text = subprocess.run([exe, 'build', '--timing', f + '.t', '--from', f + '.txt', '--steps', str(steps), '--seed', str(seed), '--builders', '1'], capture_output=True, text=True).stdout; at = text.find('loads [')
        if at < 0: continue
        loads = [int(x) for x in text[at + 7:text.index(']', at)].split(',')]; own = {}
        for v, l in zip(r['places'], loads):
            if v not in edge or v in repair: own.setdefault(far.get(v, 9), []).append(l)
        top = max(max(l) for l in own.values())
        if best is None or top < best[0]: best = top, own
    return said + (f' | built: PL {best[0]}, by distance ' + '; '.join(f'{d}: {sorted(l)[::-1][:12]}' for d, l in sorted(best[1].items())) if best else ' | nothing built')
jobs = [('none', []), ('one front', front[:1]), ('one back', behind[:1]), ('front', front), ('back', behind)]
with ThreadPoolExecutor(4) as pool: [print(x, flush=True) for x in pool.map(run, jobs)]
