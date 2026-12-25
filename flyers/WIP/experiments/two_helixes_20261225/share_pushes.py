"""Do the chains of the user's graph (a ring of 6, two chains that each pull half of it) help by taking over pushes? share_pushes.py EXE STEPS SEEDS [NAME..]
Every graph is estimated and its timing built SEEDS times. R = the load of a ring segment, C = of a chain segment, "above" = the blocks above 14 of the whole flyer per lap of three ring segments."""
import collections, json, os, re, statistics as st, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
exe, steps, seeds, only = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4:]

def helix(laps, long=4, chains=None, **change):
    """A ring of `laps` x 3 segments r0.., where every third one pushes a chain c0_0.. that pulls the lap; `change` says who takes over how many pushes."""
    n, chains = 3 * laps, chains or laps; a = collections.Counter()
    give = lambda s, kind, d, m=1: a.update({(s, kind, d): m})
    for i in range(n): give(f'r{i}', '>', f'r{(i + 1) % n}', 4)
    for l in range(laps):
        # r(3l) is the hub: it pushes the chain, whose segment k stands beside r(3l + 1 + k).
        c = lambda k: f'c{l}_{k}'
        if l >= chains: continue
        give(f'r{3 * l}', '>', c(0), 4)
        for k in range(long - 1): give(c(k), '>', c(k + 1), 4)
        for k in range(long - 2):
            give(c(k + 1), '<', c(k)); a[(f'r{3 * l}' if k == 0 else c(k - 1), '>', c(k))] -= 1
        # Pulls of the ring: chain segment k + 1 pulls the one that it stands beside, minus one step.
        for k in range(1, 4):
            if k < long:
                victim = f'r{(3 * l + k) % n}'; before = f'r{(3 * l + k - 1) % n}'
                if (k != 3): give(c(k), '<', victim); a[(before, '>', victim)] -= 1
        for k, m in change.get('push', {}).items():
            # Chain segment k pushes the ring segment that the one beside it pushes.
            victim = f'r{(3 * l + 2 + k) % n}'; a[(f'r{(3 * l + 1 + k) % n}', '>', victim)] -= m; give(c(k), '>', victim, m)
        for k, m in change.get('ring', {}).items():
            # The other way round: a ring segment takes over a push in the chain.
            a[(c(k - 1), '>', c(k))] -= m; give(f'r{(3 * l + k) % n}', '>', c(k), m)
    return +a

D = {'double helix': helix(2), 'single helix': helix(1), 'triple helix': helix(3), 'quadruple helix': helix(4),
     'c0 pushes one': helix(2, push={0: 1}), 'c1 pushes one': helix(2, push={1: 1}), 'c2 pushes one (helps the hub)': helix(2, push={2: 1}), 'c2 pushes two': helix(2, push={2: 2}),
     'all push one': helix(2, push={0: 1, 1: 1, 2: 1}), 'c0 and c1 push one': helix(2, push={0: 1, 1: 1}), 'single, c2 pushes one': helix(1, push={2: 1}), 'single, all push one': helix(1, push={0: 1, 1: 1, 2: 1}),
     'chains of 3': helix(2, 3), 'chains of 5': helix(2, 5)}

def run(j):
    (path, names), seed = j; out = subprocess.run([exe, 'build', '--timing', path, '--steps', str(int(steps) * len(names) // 12), '--seed', str(seed), '-o', path + f'{seed}.flyer'], capture_output=True, text=True).stdout
    m = re.search(r'loads \[(.*?)\]', out); return dict(zip(names, map(int, m[1].split(', ')))) if m and 'flies (0' in out else None
with tempfile.TemporaryDirectory() as d:
    for name, a in D.items():
        if only and name not in only: continue
        names = sorted({x for s, _, v in a for x in (s, v)}, key=lambda x: (x[0] != 'r', x)); got = collections.Counter(); [got.update({v: m}) for (s, _, v), m in a.items()]
        assert all(got[x] == 4 for x in names), (name, got)
        text = f'graph {len(names)} 4 12\n' + ''.join(f"arrow {names.index(v)} {'push' if k == '>' else 'pull'} {names.index(s)} {m}\n" for (s, k, v), m in a.items())
        e = json.loads(subprocess.run([exe, 'estimate'], input=text, capture_output=True, text=True).stdout); t = e['timing']
        if 'words' not in t: print(f'{name:32} no timing: {t}'); continue
        odd = sum('10101010' not in w + w for w in t['words']); path = d + '/' + re.sub(r'\W', '_', name); open(path, 'w').write(t['text'])
        with ThreadPoolExecutor(2) as pool: B = [b for b in pool.map(run, [((path, names), s) for s in range(1, seeds + 1)]) if b]
        if not B: print(f'{name:32} nothing built'); continue
        laps = sum(x[0] == 'r' for x in names) / 3; over = [sum(max(0, l - 14) for l in b.values()) / laps for b in B]; err = lambda x: st.stdev(x) / len(x) ** .5 if len(x) > 1 else 0
        R = [st.mean(l for x, l in b.items() if x[0] == 'r') for b in B]; C = [st.mean(l for x, l in b.items() if x[0] == 'c') for b in B]
        ring = ' '.join(f'{st.mean(b[f"r{i}"] for b in B):.1f}' for i in range(3))
        print(f"{name:32} {len(names):2} seg, odd {odd}, est PL {e['expected']:.1f} | PL {st.mean(max(b.values()) for b in B):.1f} (best {min(max(b.values()) for b in B)}) | R {st.mean(R):.2f} +- {err(R):.2f} ({ring}) C {st.mean(C):.2f} | above {st.mean(over):.1f} +- {err(over):.1f}, least {min(over):.1f}", flush=True)
