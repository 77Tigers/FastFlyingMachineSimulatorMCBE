"""6: pass the faults on in one direction. Blocks on segments at one end of the chain cost less than at the other (the timing says `extra`: that segment seems heavier), so what does not fit should drift to the cheap end.   tilt.py PLACEMENTS SEEDS SLOPE HEAT..
front: the front end is cheap, back: the back end is, flat: no slope (control). SLOPE = blocks of difference between the ends. After that 6,000 placements without heat and without a slope for all."""
import sys; import lab, zone; from zone import *; lab.EXE = lab.EXE.replace('gc-lab9.exe', 'gc-lab15.exe')
WAYS = os.environ.get('WAYS', 'flat front back').split()
def tilted(way, slope):
    p = f'{OUT}/n{M}_24_{way}{slope}.t'; lines = open(T).read().split('\n'); up = lambda i: 0 if way == 'flat' else round(slope * ((N - 1 - i) if way == 'front' else i) / (N - 1))
    open(p, 'w').write('\n'.join(l for l in lines if not l.startswith('extra')).rstrip() + '\n' + ''.join(f'extra {B + i} {20 + up(i)}\n' for i in range(N))); return p
def one(job):
    way, slope, heat, s, k, steps, shift = job; key = [*job]; f = f'{OUT}/tilt{NAME}/{"_".join(map(str, job))}.flyer'; os.makedirs(f'{OUT}/tilt{NAME}', exist_ok=True)
    chain = ','.join('0' if i < B else '1' for i in range(B + N)); o = ['--growth', '1.6,1.6', '--seed', 100 * k + s] + (options('both 0', steps, k)[2:] if shift else []) + (['--turns'] if shift == 'turns' else [])
    subprocess.run([lab.EXE, 'lab', tilted(way, slope), START[s], '--phases', f'{steps}:{heat}:0:{chain}', *map(str, o), '--last', f], capture_output=True)
    said = subprocess.run([lab.EXE, 'lab', T, f, '--phases', f'6000:0:0:{chain}', '--growth', '1.6,1.6', '--seed', str(k)], capture_output=True, text=True).stdout
    return dict(key=key, **{k: v for k, v in json.loads(said).items() if k in ('begin', 'end', 'shapes')}) if said.startswith('{') else None
if __name__ == '__main__':
    steps, seeds, slope, shift, heats = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), dict(none=False, shift=True, turns='turns')[sys.argv[4]], sys.argv[5:]; path = f'{OUT}/tilt{NAME}.jsonl'
    jobs = [[w, slope, h, s, k, steps, shift] for k in range(seeds) for w in WAYS for h in heats for s in range(len(START))]; done = [r['key'] for r in rows('tilt' + NAME)]
    for w in WAYS: tilted(w, slope)
    with ThreadPoolExecutor(14) as pool: new = [r for r in pool.map(one, [j for j in jobs if j not in done]) if r]
    with open(path, 'a') as f: f.writelines(json.dumps(r) + '\n' for r in new)
    for h in heats:
        for w in WAYS:
            r = [x for x in rows('tilt' + NAME) if x['key'][:3] == [w, slope, h] and x['key'][5:] == [steps, shift]]
            if not r: continue
            m = per_start([(x['key'][3], more(x['end'])) for x in r]); third = [np.mean([sum(max(0, l - BEST) for l in own(x['end'])[a:b]) for x in r]) for a, b in ((3, 10), (10, 17), (17, 23))]
            print(f'heat {h:5} {w:5}{" with turns" if shift == "turns" else " with shifts" if shift else ""}: {m[0]:5.1f} +- {m[1]:.1f} blocks above {BEST} (back, middle, front third {third[0]:.1f} {third[1]:.1f} {third[2]:.1f}), at {BEST} {np.mean([sum(l <= BEST for l in own(x["end"])[3:-1]) for x in r]):.1f} of 20, all in {sum(more(x["end"]) == 0 for x in r)} of {len(r)}', flush=True)
