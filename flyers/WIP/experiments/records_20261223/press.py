"""Presses on the segments that stay too heavy: each segment s has a pressure w_s, blocks that it only seems to have (the exe reads EXTRA=s:w,..),
so its price is g^(L_s + w_s). While a segment is above the target its pressure rises, else it slowly goes back to 0: a price that learns which
segment is the hard one, as the multipliers of a constrained problem do. Now and then it adds a segment, takes one out or changes a word.
press.py EXE OUT SECONDS TARGET_PL MOST_SEGMENTS STEPS FLYER...   goes on from one of the flyers, by chance; prints flyers with fewer blocks too much"""
from score import read
import glob, itertools, os, random, re, subprocess, sys, time
exe, out, seconds, target, most, steps, *flyers = sys.argv[1:]
os.makedirs(out, exist_ok=True)
target, most, end, rng = int(target), int(most), time.time() + float(seconds), random.Random()
flyers = [f for pattern in flyers for f in glob.glob(pattern)]

def start():
    file = rng.choice(flyers)
    words = [l[5:] for l in subprocess.run([exe, 'timing', file], capture_output=True, text=True).stdout.split('\n') if l.startswith('word')]
    loads = [max(m) for m in read(exe, file)[0]]
    if not loads or len(loads) != len(words): flyers.remove(file); return start()
    return file, words, loads

def cost(loads, press): return sum(2. ** (l + w - target) for l, w in zip(loads, press) if l + w > target)
def much(loads): return sum(max(0, l - target) for l in loads)

file, words, loads = start()
c, m = len(words[0]), words[0].count('1')
row = [''.join('1' if (t - a) % c < 2 * m and (t - a) % 2 == 0 else '0' for t in range(c)) for a in range(0, c, 2)]
press, best, k, since, built = [0] * len(words), much(loads), 0, 0, 0
seen = {}
while time.time() < end:
    k += 1
    edit, new, w = rng.choice(['same'] * 6 + ['add', 'word', 'goes']), list(words), list(press)
    if edit == 'add' and len(new) < most: new.append(rng.choice(row)); w.append(0)
    if edit == 'word': new[rng.randrange(len(new))] = rng.choice(row)
    if edit == 'goes':
        # A light one, as its work is little.
        at = min(rng.sample(range(len(new)), 4), key=lambda s: loads[s]); new.pop(at); w.pop(at)
    name = f'{out}/{os.getpid()}_{k}'
    open(name + '.t', 'w').write(''.join(f'word {x}\n' for x in new))
    extra = ','.join(f'{s}:{x}' for s, x in enumerate(w) if x)
    try:
        o = subprocess.run([exe, 'build', '--from', file, '--timing', name + '.t', '--seed', str(rng.randrange(1 << 20)), '--steps', steps, '-o', name + '.flyer'],
                           capture_output=True, text=True, env=os.environ | {'EXTRA': extra}, timeout=20).stdout
    except subprocess.TimeoutExpired: o = ''
    os.remove(name + '.t')
    got = re.search(r'loads \[(.*?)\], flies \(0', o)
    fresh = [int(l) for l in got[1].split(',')] if got else None
    built += got is not None
    if fresh and (edit == 'same' or cost(fresh, w) <= cost(loads, press) * rng.uniform(1, 1.3)):
        old, file, words, loads, press = file, name + '.flyer', new, fresh, w
        seen[much(loads)] = seen.get(much(loads), 0) + 1
        if much(loads) < best or max(loads) <= target:
            best, since = much(loads), k; print(f'{k} {edit} {len(words)} segments, {best} too much, mean {sum(loads) / len(loads):.2f}, {file}', flush=True)
            if best == 0: break
    elif got and os.path.exists(name + '.flyer'): os.remove(name + '.flyer')
    press = [min(p + (rng.random() < .5), 9) if l > target else max(p - (rng.random() < .15), 0) for p, l in zip(press, loads)]
    if k - since > 150: file, words, loads = start(); press, since = [0] * len(words), k
print(k, 'tries,', built, 'built; least', best, 'too much; how often each much:', sorted(seen.items())[:8])
