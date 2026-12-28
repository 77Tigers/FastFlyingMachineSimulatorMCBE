"""N2 without a loop of its own at the back: which words can the segments near the back have? closed.py [LONGEST TRANSITION]
Every segment is pushed once by the one behind it and pulled once by the one in front (like the known middle, and like bank/pl6/ring8_2p5). The back segment has nobody behind it: it is only pulled, once by each chain, and pushes each once. Further on the chains are the known middle: moves 0 and 2, each segment 4 ticks before the one behind it.
Prints every way from the back to the known middle: the words, the phase that the middle has then, and how far the chain gets ahead."""
import itertools, json, os, subprocess, sys
from grow import EXE
def options(moves, cycle):
    d = json.loads(subprocess.run([EXE, 'options', str(moves), str(cycle), str(cycle)], capture_output=True, text=True).stdout); word = [tuple(i for i, c in enumerate(w) if c == 'm') for w in d['words']]; return word, d['options']
WORDS, OPTIONS = options(2, 8); BY = {}
for o in OPTIONS: BY.setdefault((WORDS[o['x']], WORDS[o['y']], o['kind']), set()).add((o['t'], o['ahead']))
def chains(back, longest):
    """Ways from the back segment on: (tick at which it is pulled by this chain, the words, phase of the last one, how far the last is ahead)."""
    out = []
    def go(line, pushed, ahead, first):
        s = line[-1]; free = next(t for t in s if t != pushed); start = next((t for t in s if (t + 2) % 8 in s), None)
        if start is not None and pushed == start and free == (start + 2) % 8: out.append((first, tuple(line), start, ahead)); return
        if len(line) == longest + 1: return
        for n in WORDS:
            pulls = {a for t, a in BY.get((n, s, 'pull'), ()) if t == free}
            for t, a in BY.get((s, n, 'push'), ()) if pulls else (): go([*line, n], t, ahead - a, first)
    for n in WORDS:
        for tp, ap in BY.get((n, back, 'pull'), ()):
            for t, a in BY.get((back, n, 'push'), ()): go([n], t, -a, tp)
    return out
if __name__ == '__main__':
    longest = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for back in WORDS:
        if back[0] != 0: continue
        ways = sorted(set(chains(back, longest)), key=lambda w: (len(w[1]), w)); a, b = ([w for w in ways if w[0] == t] for t in back)
        pairs = sorted((len(p[1]) + len(q[1]), p, q) for p in a for q in b if (p[2] - q[2]) % 4 == 0)
        print('back', back, len(a), len(b), 'pairs', len(pairs))
        for x in pairs[:8]: print('  ', x)
