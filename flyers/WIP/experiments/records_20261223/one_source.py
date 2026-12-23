"""mv4 graphs: every segment gets all its four moves from one segment that pushes it (nothing else could be built at 3.33 bps). A ring, and maybe segments pushed from it.
one_source.py OUT COUNT"""
import os, random, sys
out, count = sys.argv[1], int(sys.argv[2]); os.makedirs(out, exist_ok=True)
seen = set()
while len(seen) < count:
    r, extra = random.randint(3, 12), random.choice((0, 0, 0, 1, 2, 3))
    steps = [random.choice((1, 2)) for _ in range(r)]
    if sum(steps) % 3: continue
    at = [sum(steps[:i]) % 3 for i in range(r)]; source = [(i + 1) % r for i in range(r)]
    for _ in range(extra): s = random.randrange(len(at)); source.append(s); at.append((at[s] - random.choice((1, 2))) % 3)
    key = (min(tuple(steps[i:] + steps[:i]) for i in range(r)), tuple(source[r:]), tuple(at[r:]))
    if key in seen: continue
    seen.add(key)
    with open(f'{out}/o{len(seen)}.t', 'w') as f:
        f.write(''.join(f'word {("0" * a + "100" * 4)[:12]}\n' for a in at) + ''.join(f'arrow {v} push {s} 4\n' for v, s in enumerate(source)))
