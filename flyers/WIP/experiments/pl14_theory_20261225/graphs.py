"""Graphs written by hand as text and built: graphs.py STEPS SEEDS NAME..   (the names are below). Loads by name; the loop is X (busy), B (pushes X), S (pushes B); F0 F1 .. the front. 'S>B3' S pushes B three times, 'X<F0' : F0 pulls X once.
Phases in ticks: X 8, B 0, S 4, F0 4, F1 0, F2 8, F3 4, F4 0."""
import sys, re, collections, rings, subprocess, os
from concurrent.futures import ThreadPoolExecutor
W = lambda s: ''.join('1' if (t - s) % 12 in (0, 2, 4, 6) else '0' for t in range(12)); PHASE = {'X': 8, 'B': 0, 'S': 4, 'T': 4, 'Y': 8, 'C': 0}
def phase(n): return PHASE[n[0]] if n[0] in PHASE else (4 - 4 * int(n[1:])) % 12
FRONT = 'X>F03 F0>F13 F1>F23 F2>F34 F3>F44 F0<F1 F1<F2 F2<F3'
G = {
 'base': f'S>B3 B>X3 X>S3 X<F0 B<X S<F1 {FRONT}',                       # loop_of_3_two_at_15
 'pull2': f'S>B2 B<F0 B>X3 X>S3 X<F0 B<X S<F1 {FRONT}',                 # slot 2 of B is a pull by F0, which has not to reach for that
 'pull2s': f'S>B2 B<S B>X3 X>S3 X<F0 B<X S<F1 {FRONT}',                 # the same by S
 'push1': f'S>B2 F0>B1 B>X3 X>S3 X<F0 B<X S<F1 {FRONT}',                # F0 pushes B once
 'twin': f'S>B2 F0>B1 B>X3 X>S4 X<F0 B<F2 {FRONT}',                    # nine_segments_one_at_17
 'xpull2': f'S>B3 B>X2 X<S X>S3 X<F0 B<X S<F1 {FRONT}',                 # slot 2 of X pulled by phase 0: see below
}
def text(g):
    a = collections.Counter(); names = []
    for w in g.split():
        s, k, v = re.match(r'([A-Z]\d?)([<>])([A-Z]\d?)', w).groups(); s, v = w.split(k)[0], w.split(k)[1]
        if k == '>': c = int(v[-1]); v = v[:-1]; a[v, 'push', s] += c
        else: s, v = v, s; a[v, 'pull', s] += 1
        names += [n for n in (s, v) if n not in names]
    names.sort(key=lambda n: ('XBSTYCF'.index(n[0]), n)); at = names.index
    for n in names: assert sum(c for (v, _, _), c in a.items() if v == n) == 4, (n, g)
    return names, '\n'.join(['word ' + W(phase(n)) for n in names] + [f'arrow {at(v)} {k} {at(s)} {c}' for (v, k, s), c in a.items()]) + '\n'
def run(name, g, steps, seeds, top=2):
    names, t = text(g); rows = [rings.build(t, 'g_' + name, steps, s) for s in seeds]; ok = [(sum(max(0, v - 14) for v in l), l, f) for l, f in rows if isinstance(l, list)]
    if not ok: print(name, 'not built', rows[0][0]); return
    ok.sort(key=lambda r: (r[0], r[1]))
    print(f'{name}: over 14 {[o for o, _, _ in ok]}', flush=True)
    for o, l, f in ok[:top]: print('   ', o, os.path.basename(f), subprocess.run([sys.executable, 'named.py', f, f'out/g_{name}.t', ','.join(names)], capture_output=True, text=True).stdout.strip(), flush=True)
if __name__ == '__main__':
    steps, seeds = int(sys.argv[1]), range(1, int(sys.argv[2]) + 1)
    for n in sys.argv[3:]: run(n, G[n], steps, seeds)
