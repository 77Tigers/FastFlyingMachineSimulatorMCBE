"""How light flyers at 3.33 bps got per rhythm of their back segments (nobody pushes those), in the database of builds: back_rhythms.py"""
import collections, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers', 'data')]
import builds, next_step
out = collections.defaultdict(list); turn = lambda w: min(w[t:] + w[:t] for t in range(len(w)))
for (words, arrows), loads, how in builds.Builds().rows():
    if not words or len(words[0]) != 12 or words[0].count('1') != 4 or len(loads) != len(words): continue
    pushed = {v for v, k, _ in arrows if k == 'push'}; backs = [v for v in range(len(words)) if v not in pushed]
    got = collections.Counter()
    for (v, _, _), n in arrows.items(): got[v] += n
    if not backs or any(got[v] != 4 for v in range(len(words))): continue
    gives = [sum(k == 'push' and s == b for v, k, s in arrows) for b in backs]
    out[tuple(sorted({turn(words[v]) for v in backs})), min(len(backs), 2), len(backs) > 1 and min(gives) > 1].append((next_step.level(loads), len(loads)))
for (rhythm, backs, two), all in sorted(out.items(), key=lambda b: min(b[1])):
    print(f'{min(all)[0]:.2f} ({min(all)[1]} segments), {len(all)} builds:', *rhythm, '|', '1 back' if backs == 1 else '2 or more backs', '| each pushes 2 or more segments' if two else '')
