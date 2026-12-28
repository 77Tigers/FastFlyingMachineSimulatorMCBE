"""A chain that grows at the front end of a graph: `text(FLYER graph, end, count)` gives the timing of that graph with COUNT more segments in a row, each pushed by the one before for all of its moves.   grow.py FLYER END COUNT OUT.t [HEAVIER]
Only the graph of FLYER is used, not its blocks. HEAVIER: the new segments count so many blocks more, so that the builder keeps them light."""
import os, re, subprocess, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); EXE = os.path.join(R, 'target', 'release', 'gc-lab15.exe')
def timing(file): return open(file).read() if file.endswith('.t') else subprocess.run([EXE, 'timing', file], capture_output=True, text=True).stdout
def text(file, end, count, heavier=0, lag=4):
    t = [l for l in timing(file).splitlines() if l and not l.startswith('loads')]; words = [l for l in t if l.startswith('word')]; dots = [l for l in t if l.startswith('dot')]; rest = [l for l in t if l[:4] not in ('word', 'dot ')]; n = len(words); moves = words[end].split()[1].count('1'); w = words[end].split()[1]
    new = lambda s: s if s < n else s + count  # dots are numbered after the segments
    rest = [' '.join([p[0], p[1], p[2], str(new(int(p[3]))), *p[4:]]) if (p := l.split())[0] == 'arrow' else l for l in rest]
    for k in range(count): w = w[lag:] + w[:lag]; words.append(f'word {w}'); rest.append(f'arrow {n + k} push {end if k == 0 else n + k - 1} {moves}'); rest += [f'extra {n + k} {heavier}'] * (heavier > 0)
    return '\n'.join(words + dots + rest) + '\n'
if __name__ == '__main__': open(sys.argv[4], 'w').write(text(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[5]) if len(sys.argv) > 5 else 0))
