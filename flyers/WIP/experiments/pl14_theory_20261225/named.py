"""Loads of a built flyer by the names of its timing: named.py FLYER TIMING NAME,NAME..   The builder may number segments anew, so they are matched by graph."""
import sys, re, subprocess, itertools, collections, budget as B
def graph(f):
    t = open(f).read() if f.endswith('.t') else subprocess.run([B.EXE, 'timing', f], capture_output=True, text=True).stdout
    return re.findall(r'^word (\d+)', t, re.M), {(int(v), k, int(s), int(c)) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', t, re.M)}
def match(a, b):
    """Which segment of b each one of a is (words may be turned together in time)."""
    (wa, xa), (wb, xb) = a, b; n = len(wa)
    for shift in range(12):
        turn = [w[shift:] + w[:shift] for w in wa]; adj = lambda arrows: collections.Counter
        def go(m):
            i = len(m)
            if i == n: return m
            for j in range(n):
                if j in m or turn[i] != wb[j]: continue
                m2 = m + [j]
                if all(((m2[v], k, m2[s], c) in xb) for v, k, s, c in xa if max(v, s) == i): 
                    r = go(m2)
                    if r: return r
        if (r := go([])): return r
if __name__ == '__main__':
    f, t, names = sys.argv[1], sys.argv[2], sys.argv[3].split(','); m = match(graph(t), graph(f)); seg = re.findall(r'load (\d+) = (\d+) glue \+ (\d+) power \+ (\d+) pistons', subprocess.run([B.EXE, 'pistons', f], capture_output=True, text=True).stdout)
    print(' '.join(f'{n}:{seg[j][0]}={seg[j][1]}+{seg[j][2]}+{seg[j][3]}' for n, j in zip(names, m)))
