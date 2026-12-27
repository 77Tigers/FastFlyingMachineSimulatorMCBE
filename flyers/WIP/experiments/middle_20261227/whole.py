"""A whole flyer around an endless middle of tools/chain_floor.py: whole.py MOVES COPIES UNIT(as chain.py) FILE.txt BEFORE STEPS SEEDS OUT [SEGMENTS THAT REPEAT IN FILE]
The middle of FILE becomes the segments of the chain from number BEFORE on; the builder goes on from there and adds a back, a front and what is missing."""
import re, subprocess, sys, chain
def words_of(name, words, total): return [name.get(s) or words[0] for s in range(total)]
def named(file, back, before, total, every):
    """The text with the numbers that the segments have in the timing: the back first, then the chain to the front. In FILE higher numbers are further back, and the second half stands for the copies before the first."""
    lines = open(file).read().splitlines(); words = [l for l in lines if l.startswith('word')]; n = len(words); order = lambda s: s if s // every <= n // every // 2 else s - n; low = min(map(order, range(n))); top = max(map(order, range(n)))
    new = lambda s: back + before + top - order(s); out = []; name = {new(s): words[s] for s in range(n)}
    listed = lambda w: w if w in '-*' else ','.join(str(new(int(x))) for x in w.split(','))
    blocks = []
    for l in lines[n:]:
        p = l.split(' ')
        if p[0] == 'cell': out.append(' '.join(['cell', str(new(int(p[1]))), *p[2:]]))
        elif p[0] == 'piston': blocks.append((int(p[1]), [' '.join(['piston', str(new(int(p[1]))), *p[2:]])], set()))
        else: blocks[-1][1].append(' '.join([*p[:6], *map(listed, p[6:])])); blocks[-1][2].update(int(x) for w in p[6:] if w not in '-*' for x in w.split(','))
    # The ends of the piece: pistons that need what would be there further on are left out, for the builder to make.
    while True:
        with open(file + '.ends', 'w') as f: f.write('\n'.join([*words_of(name, words, total), *out, *(t for _, text, _ in blocks for t in text)]))
        said = subprocess.run([chain.EXE, 'arrange', '-', file + '.ends', file + '.flyer'], capture_output=True, text=True).stdout; bad = {int(x) for x in re.findall(r'^ +piston (\d+) at', said, re.M)}
        if not bad: break
        blocks = [b for i, b in enumerate(blocks) if i not in bad]
    out += [t for _, text, _ in blocks for t in text]
    return [name.get(s) for s in range(total)], out
if __name__ == '__main__':
    moves, copies, unit, file, before, steps, seeds, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7]), sys.argv[8]
    text, b, p = chain.text(moves, copies, unit); own = [l.split()[1] for l in text.splitlines() if l.startswith('word')]; have, rest = named(file, b, before, len(own), int(sys.argv[9]) if len(sys.argv) > 9 else p); c = len(own[0])
    # The clock of the file, turned to that of the timing.
    first = next(s for s in range(len(own)) if have[s]); turn = next(t for t in range(c) if all(not h or h.split()[1][-t:] + h.split()[1][:-t] == w for h, w in zip(have, own)))
    late = lambda w: ''.join(w[(t + turn) % c] for t in range(c)); lines = [h or f'word {late(w)} slime' for h, w in zip(have, own)]
    open(out + '.txt', 'w').write('\n'.join(lines + rest))
    for seed in range(1, seeds + 1):
        got = chain.build(moves, copies, unit, steps, seed, out=f'{out}_{seed}.flyer', known=out + '.txt')
        if isinstance(got, str) or not got: print(seed, got); continue
        print(seed, 'back', got[0], 'chain', [x for c_ in got[1] for x in c_], 'PL of the chain', max(x for c_ in got[1] for x in c_), flush=True)
