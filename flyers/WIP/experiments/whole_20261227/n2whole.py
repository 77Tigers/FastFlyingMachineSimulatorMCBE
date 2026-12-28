"""N2: a known middle and front (two chains that meet; LENGTH_FILE is what middle_20261227/longer.py wrote, in out/) with a new back around them: n2whole.py FLYER LENGTH_FILE PLACEMENTS HEAT SEEDS SOURCE:START..
FLYER gives the graph of the back, SOURCE is its segment that pushes the first one of both chains. One builder; only the back and the first segments of the chains are worked on. Every result goes to out/n2whole.jsonl."""
import json, os, re, subprocess, sys, threading; from concurrent.futures import ThreadPoolExecutor
import pair; from grow import R, EXE, timing
HERE = os.path.dirname(os.path.abspath(__file__)); OLD = HERE + '/out'
def hints(file, words, first):
    """The text of the known chains with the numbers of the new timing: there the 4 segments of the old back come first, here `first` segments."""
    lines = open(file).read().splitlines(); old = [l for l in lines if l.startswith('word')]; new = lambda s: s - 4 + first; colour = {new(i): l.split()[2] for i, l in enumerate(old) if i >= 4}
    listed = lambda w: w if w in '-*' else ','.join(str(new(int(x))) for x in w.split(',')); out = []
    for l in lines[len(old):]:
        p = l.split(' ')
        out.append(' '.join([p[0], str(new(int(p[1]))), *p[2:]]) if p[0] in ('cell', 'piston') else ' '.join([*p[:6], *map(listed, p[6:])]))
    return '\n'.join([f'{w} {colour.get(i, "slime")}' for i, w in enumerate(words)] + out)
def make(flyer, file, source, start):
    length = (sum(l.startswith('word') for l in open(f'{OLD}/{file}.t')) - 5) // 2; t = pair.text(flyer, source, start, length, 0); lines = t.splitlines(); words = [l for l in lines if l.startswith('word')]; n = len(words) - 2 - 2 * length
    turned = lambda w: 'word ' + (w[5:] + w[5:])[start:start + 8]; lines = [turned(l) if l.startswith('word') else l for l in lines if not l.startswith('extra')]; name = f'{HERE}/out/{os.path.basename(flyer)[:-6]}_{os.path.basename(file)}_{source}_{start}'
    open(name + '.t', 'w').write('\n'.join(lines) + '\n'); open(name + '.txt', 'w').write(hints(f'{OLD}/{file}.txt', [turned(w) for w in words], n + 1)); return name, n, length
if __name__ == '__main__':
    flyer, file, steps, heat, seeds = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); lock = threading.Lock(); made = {j: make(flyer, file, *map(int, j.split(':'))) for j in sys.argv[6:]}
    def one(job):
        j, s = job; name, n, length = made[j]; near = {n, *(n + 1 + k * length + i for k in (0, 1) for i in range(3))}; field = ','.join('1' if i < n or i in near else '0' for i in range(n + 2 + 2 * length)); out = f'{name}_{steps}_{heat}_{s}.flyer'
        # The chains may not get heavier than 5 where they are not.
        said = subprocess.run([EXE.replace('lab15', 'lab16'), 'lab', name + '.t', name + '.txt', '--phases', f'{steps}:{heat}:0:{field}', '--hold', '5', '--seed', str(s), '-o', out], capture_output=True, text=True); r = json.loads(said.stdout) if said.stdout.startswith('{') else None
        if not r: return j, s, None, said.stderr[-300:]
        b = r['best']; back = [b[i] for i in range(len(b)) if i < n or i in near]; rest = [b[i] for i in range(len(b)) if not (i < n or i in near)]
        with lock, open(HERE + '/out/n2whole.jsonl', 'a') as f: f.write(json.dumps(dict(file=out, back=back, rest=rest)) + '\n')
        return j, s, back, rest
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 6))) as pool: got = list(pool.map(one, [(j, s) for s in range(1, seeds + 1) for j in made]))
    for j, s, back, rest in sorted(got, key=lambda g: sorted(g[2] or [99], reverse=True)): print(j, s, 'back', back and sorted(back, reverse=True), 'middle and front', rest if back is None else f'{max(rest)} (above 5: {sum(x > 5 for x in rest)} of {len(rest)})', flush=True)
