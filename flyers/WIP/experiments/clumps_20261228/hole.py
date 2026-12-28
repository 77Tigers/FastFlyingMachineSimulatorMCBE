"""What does one segment at the back cost, deep inside the tiling? hole.py EXE TILES PIECE SIZE OUT STEPS SEEDS: SIZE places around the first one, without the pusher of the first one. The first one has to get pulls from others instead; everybody else who misses something
is moved from outside. Built from the blocks of the tiling. Prints the loads of the first one, and of those that are moved from inside, without and with the hole. A list of numbers after SEEDS: instead everything that is on the average further back than that is gone, a whole back."""
import json, os, subprocess, sys; from concurrent.futures import ThreadPoolExecutor; import clump, power
exe, tiles, piece, size, out, steps, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], int(sys.argv[6]), int(sys.argv[7])
tile = json.loads([l for l in open(tiles) if l[0] == '{'][0]); tile['lamp'] = 3; sites = clump.places(tile, 4); need = [(p['pull'], (*p['by']['to'], p['by']['x'], p['by']['lag'])) for p in tile['pistons']]; lamps = [None if w == 'own' else w for w in power.which(exe, tile, piece)]
near = {v: {clump.beside(tile, v, w) for _, w in need} for v in sites}; lamp = {v: {clump.beside(tile, v, w) for w in lamps if w and w != 'none'} for v in sites}; back = {v: set() for v in sites}; [back[u].add(v) for v in sites for u in near[v] if u in back]
got = [(0, 0, 0, 0)]
while len(got) < size: inside = set(got); got.append(max((s for s in sites if s not in inside), key=lambda s: (len(near[s] & inside) + len(back[s] & inside), -abs(s[0]) - abs(s[1]))))
first = got[0]; pushers = {clump.beside(tile, first, w) for pull, w in need if not pull}
def loads(name, places, repair, seed, pulled=None):
    inside = set(places); given = {v for v in places if not (near[v] | lamp[v]) <= inside and v not in repair}; r = clump.solve(tile, lamps, len(places), 13, 4, 8, 20, 5, fixed=inside, given=given, free=repair, pulled=repair if pulled is None else pulled)
    if 'text' not in r: return name, r['status']
    f = f'{out}_{name}_{seed}'; open(f + '.t', 'w').write(r['text']); open(f + '.txt', 'w').write(clump.cut(tile, piece, r['places']))
    text = subprocess.run([exe, 'build', '--timing', f + '.t', '--from', f + '.txt', '--steps', str(steps), '--seed', str(seed), '--builders', '4'], capture_output=True, text=True).stdout; at = text.find('loads [')
    if at < 0: return name, 'nothing built'
    all_ = dict(zip(r['places'], (int(x) for x in text[at + 7:text.index(']', at)].split(',')))); by = [a for a in r['made'] if r['places'][a[0]] == first]
    return name, f"first {all_[first]}, moved by {[(a[2], 'tile' if a[5] else 'new', all_[r['places'][a[3]]]) for a in by]}, {len(given)} from outside {sorted((all_[v] for v in given), reverse=True)}, repaired {sorted((all_[v] for v in repair), reverse=True)}, others from inside {sorted((l for v, l in all_.items() if v not in given and v not in repair), reverse=True)}, problems besides the outside {[l.strip() for l in text.splitlines() if l.startswith('   ') and 'is hit' not in l][:3]}"
high = lambda v: round(v[2] - v[3] * tile['moves'] / tile['cycle'], 6)  # how far in front, on the average over the cycle
def plate(low):
    """The tiling cut off behind the first place: everything further back is gone, and all that lost only pushers by that get pulls instead."""
    ball = [v for v in got if high(v) >= low]; inside = set(ball); lost = [v for v in ball if near[v] - inside and all(high(w) < low for w in near[v] - inside)]
    return ball, lost
def more(low, how):
    """The same with less from outside: "front": those that only miss pullers get other movers too; "whole": all do, so that is a flyer. "some10": the 10 nearest to the first place."""
    ball, lost = plate(low); inside = set(ball); lack = [v for v in ball if near[v] - inside or lamp[v] - inside]
    front = [v for v in lack if v not in lost and all(clump.beside(tile, v, w) in inside for pull, w in need if not pull)]
    if how[:4] == 'some': return ball, lost + [v for v in ball if v in lack and v not in lost][:int(how[4:])], lost  # the ball grew from the first place
    return ball, lost + front if how == 'front' else lack, lost
with ThreadPoolExecutor(3) as pool:
    lows = [float(x) for x in sys.argv[8].split(',')] if len(sys.argv) > 8 else []; jobs = [('hole', [v for v in got if v not in pushers], [first], s) for s in range(1, seeds + 1)] if not lows else [(f'plate{low}', *plate(low), s) for low in lows for s in range(1, seeds + 1)]
    if len(sys.argv) > 9: jobs = [(f'{how}{low}', b, r, s, p) for how in sys.argv[9].split(',') for low in lows for b, r, p in [more(low, how)] for s in range(1, seeds + 1)]
    for job, (name, said) in zip(jobs, pool.map(lambda j: loads(*j), jobs)): print(name, len(job[1]), 'places,', len(job[2]), 'repaired;', said, flush=True)
