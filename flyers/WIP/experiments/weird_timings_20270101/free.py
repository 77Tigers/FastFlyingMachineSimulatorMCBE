"""Whole flyers that the builder designs itself: only the start times are given, and every segment may move every other one. Which start times are good is found by climbing: one or two of them change, one more or one less, and the
lightest (`next_step.level`) goes on. To compare timings with each other, and for start graphs at timings that the estimate does not know.

usage: python free.py NAME WORD SIZE MINUTES JOBS [STEPS]        everything is kept in out/free/NAME/, a line per build in log.jsonl"""
import json, os, random, re, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../../../..'); sys.path.append(os.path.join(ROOT, 'tools')); import next_step
EXE = os.environ.get('EXE') or os.path.join(ROOT, 'target/release/graph-construct.exe'); WITHOUT = os.environ.get('WITHOUT', 'rod stone terracotta')
name, word, size, minutes, jobs = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); steps = int(sys.argv[6]) if len(sys.argv) > 6 else 10000
out = os.path.join(HERE, 'out', 'free', name); os.makedirs(out, exist_ok=True); c = len(word); beat = 1 if c % 2 or '1' in word[1::2] else 2; end = time.time() + 60 * minutes; lock = threading.Lock(); known = []; seen = set(); rng = random.Random(1)
def turn(d): d %= c; return word[-d:] + word[:-d] if d else word
def first(lags): return min(tuple(sorted((l - a) % c for l in lags)) for a in lags)
def child():
    with lock:
        for _ in range(1000):
            good = sorted(known, key=lambda k: k[0])[:6]
            if len(known) < 2 * jobs or rng.random() < .15 or not good: lags = [rng.randrange(0, c, beat) for _ in range(size)]
            else:
                lags = list(rng.choice(good)[1])
                for _ in range(rng.choice((1, 1, 2))):
                    kind = rng.random()
                    if kind < .3: lags.append(rng.randrange(0, c, beat))
                    elif kind < .5 and len(lags) > 4: lags.pop(rng.randrange(len(lags)))
                    else: lags[rng.randrange(len(lags))] = rng.randrange(0, c, beat)
            lags = first(lags)
            if lags not in seen: seen.add(lags); return lags
def work():
    while time.time() < end:
        lags = child(); path = os.path.join(out, f'{time.time_ns()}')
        open(path + '.t', 'w').write(''.join(f'word {turn(d)}\n' for d in lags) + (f'without {WITHOUT}\n' if WITHOUT else '')); began = time.time()
        said = subprocess.run([EXE, 'build', '--timing', path + '.t', '--steps', str(steps), '--builders', '1', '--seed', str(rng.randrange(10 ** 6)), '-o', path + '.flyer'], capture_output=True, text=True).stdout
        m = re.search(r'loads \[([^\]]*)\], flies \(0 problems\)', said); loads = [int(x) for x in m[1].split(',')] if m else None; level = next_step.level(loads) if loads else 99
        with lock:
            best = min((k[0] for k in known), default=99); known.append((level, lags, path)); open(os.path.join(out, 'log.jsonl'), 'a').write(json.dumps(dict(word=word, lags=lags, steps=steps, loads=loads, level=level, file=path + '.flyer', seconds=round(time.time() - began, 1))) + '\n')
            if level < best: print(f'{(end - time.time()) / 60:.1f} min left: PL{max(loads)} {level:.2f} {len(lags)} segments, starts {lags}, {time.time() - began:.0f} s', flush=True)
threads = [threading.Thread(target=work) for _ in range(jobs)]; [t.start() for t in threads]; [t.join() for t in threads]
print(f'{name}: {len(known)} builds, best {min(known)[0]:.2f}', min(known)[2] + '.flyer')
