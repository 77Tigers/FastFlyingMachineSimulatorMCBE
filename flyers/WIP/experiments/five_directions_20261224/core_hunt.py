"""How light can the back be if the chain in front may weigh anything? core_hunt.py EXE OUT SECONDS STEPS [SEED] [EXTRA]
Four copies in a round, each: 0 busy (A4), 1 back (A0), 2 pusher (A2), and a chain 3 (A2), 4 (A0), 5 (A4), 6 (A2), 7 (A0). The pushes stay, who pulls which of the three and
how often is random. The three count EXTRA blocks heavier than they are, so all work goes to the chain. Prints the heaviest of each kind, the lightest cores last."""
import os, random, re, subprocess, sys, time
exe, out, secs, steps = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4]; rng = random.Random(int(sys.argv[5]) if len(sys.argv) > 5 else 1); extra = int(sys.argv[6]) if len(sys.argv) > 6 else 8
os.makedirs(out, exist_ok=True); phase = [4, 0, 2, 2, 0, 4, 2, 0]; N = 8; end = time.time() + secs
word = lambda j: ''.join('10' if (s - j) % 6 < 4 else '00' for s in range(6))
seen = {}
while time.time() < end:
    join = rng.choice([0, 1, 1, 1, 2]); arrows = {}  # which push of the loop goes to the next copy
    for v, src in ((0, 1), (1, 2), (2, 0)):
        pulls = []
        for slot in rng.choice([(3,), (3,), (1,), (3, 1), (3, 1), (3, 1)]):
            p = (phase[v] + slot + 1) % 6; far = [s for s in range(3, N) if phase[s] == p] + [s for s in range(3) if phase[s] == p and rng.random() < .3]
            pulls.append((rng.choice(far), rng.choice([0, 0, 0, 1, -1, 2])))
        arrows[v] = (src, (-1 if v == join else 0), 4 - len(pulls), pulls)
    chain = {3: (0, 1), 4: (3, 1), 5: (4, 1), 6: (5, 0), 7: (6, 0)}
    text = ''.join(f'word {word(phase[k % N])}\n' for k in range(4 * N))
    for c in range(4):
        at = lambda s, d: (s + N * (c + d)) % (4 * N)
        for v, (src, d, n, pulls) in arrows.items():
            text += f'arrow {at(v, 0)} push {at(src, d)} {n}\n' + ''.join(f'arrow {at(v, 0)} pull {at(s, e)} 1\n' for s, e in set(pulls))
        for v, (src, pull) in chain.items():
            text += f'arrow {at(v, 0)} push {at(src, 0)} {4 - pull}\n' + (f'arrow {at(v, 0)} pull {at(v + 1, 0)} 1\n' if pull else '')
    name = f"{join}_" + '_'.join(''.join(f'{s}{ {0: "", 1: "n", -1: "p", 2: "o"}[e]}' for s, e in pulls) for _, _, _, pulls in arrows.values())
    if name in seen: continue
    plain = f'{out}/{name}.t'; open(plain, 'w', newline='\n').write(text); t = f'{out}/{name}_extra.t'; open(t, 'w', newline='\n').write(text + ''.join(f'extra {s} {extra}\n' for s in range(4 * N) if s % N < 3))
    o = subprocess.run([exe, 'build', '--timing', t, '--steps', steps, '--seed', '1', '-o', f'{out}/{name}.flyer'], capture_output=True, text=True).stdout; r = re.search(r'loads \[(.*?)\]', o)
    if not r: seen[name] = (99, 99, o.strip()[:60]); continue
    L = list(map(int, r[1].split(','))); by = [max(L[s] for s in range(4 * N) if s % N == k) for k in range(N)]
    seen[name] = (sum(by[:3]), max(by[:3]), by)
for name, x in sorted(seen.items(), key=lambda x: str(x[1][:2]) if x[1][0] == 99 else f'{x[1][0]:02}{x[1][1]:02}'): print(name, x)
