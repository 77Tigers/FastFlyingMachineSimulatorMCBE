"""Graphs from the arrows that swap_arrows.py found to work.
patterns.py OUT WORD FOUND COUNT   writes every pattern used by all segments, one segment per phase (all.t..), and COUNT graphs with random phases and patterns (mix.t..)"""
import os, random, re, sys
out, word, found, count = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); os.makedirs(out, exist_ok=True)
period = next(t for t in range(1, len(word) + 1) if word[t:] + word[:t] == word)
patterns = []
for l in open(found):
    if re.match(r'\s+\d+\s+(push|pull)', l): patterns.append((int(l.split()[0]), [(p, int(t), int(n)) for p, t, n in re.findall(r'(push|pull) (\d+): (\d+)', l)]))
at = lambda t: word[-t:] + word[:-t] if t else word
def write(name, phases, arrows):
    open(f'{out}/{name}.t', 'w').write(''.join(f'word {at(t)}\n' for t in phases) + ''.join(f'arrow {v} {p} {s} {n}\n' for v, p, s, n in arrows))
for k, (_, pattern) in enumerate(patterns): write(f'all{k}', range(period), [(v, p, (v + t) % period, n) for v in range(period) for p, t, n in pattern])
made = 0
while made < count:
    phases = random.sample(range(period), random.randint(5, period)); arrows = []
    for v, a in enumerate(phases):
        fits = [(w, x) for w, x in patterns if all((a + t) % period in phases for _, t, _ in x)]
        if not fits: break
        arrows += [(v, p, phases.index((a + t) % period), n) for p, t, n in random.choices([x for _, x in fits], [w for w, _ in fits])[0]]
    else: write(f'mix{made}', phases, arrows); made += 1
print(len(patterns), 'patterns')
