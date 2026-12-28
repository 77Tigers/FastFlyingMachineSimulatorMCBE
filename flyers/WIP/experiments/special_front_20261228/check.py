"""Does a front really work? Makes an extension contract (flyers/extension_bank/README.md) of a piece and runs it in the simulator, 80 samples per order: check.py EXE PIECE OUT_FOLDER. PIECE: the text that `graph-construct build -o X.txt` writes, of a graph with segments that something outside moves.
Only those outside segments get their moves by force; the front and the back segments move by their own pistons, with the lowest push limit that these need."""
import json, os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])); sys.path[:0] = [ROOT, os.path.join(ROOT, 'tools')]
import fastflyer, graphs
exe, piece, out = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
lines = [l.split() for l in open(piece)]; words = [l[1] for l in lines if l[0] == 'word']; C = len(words[0])
cells = [(int(l[1]), l[2], (int(l[5]), int(l[3]), int(l[4]))) for l in lines if l[0] == 'cell']  # segment, kind, (x, y, z)
timing = sys.argv[4] if len(sys.argv) > 4 else None
if not timing: sys.exit('check.py EXE PIECE OUT_FOLDER TIMING')
text = open(timing).read(); outside = {int(l.split()[1]) for l in text.splitlines() if l.startswith('given')}
copy = os.path.join(out, 'now.txt'); open(copy, 'w').write(open(piece).read()); file = os.path.join(out, 'candidate.flyer')
said = subprocess.run([exe, 'build', '--timing', timing, '--from', copy, '--steps', '1', '--builders', '1', '-o', file], capture_output=True, text=True).stdout; os.remove(copy)
loads = graphs.loads_in(said); need = max(l for v, l in enumerate(loads) if v not in outside)
flyer = fastflyer.Flyer.load(file); flyer.push_limit = need; flyer.save(file)
glue = {tuple(c) for c, b in flyer.blocks() if b.kind in (fastflyer.Kind.SLIME, fastflyer.Kind.HONEY)}
low = lambda some: [min(p[k] for p in some) for k in range(3)]
for start in range(0, C, 2):  # the file may begin at another tick of the cycle than the words
    at = [(s, kind, (x + words[s][:start].count('1'), y, z)) for s, kind, (x, y, z) in cells]
    ours = {p for _, kind, p in at if kind == 'Glue'}; by = [a - b for a, b in zip(low(glue), low(ours))]
    if {tuple(v + d for v, d in zip(p, by)) for p in ours} == glue: break
else: sys.exit('the blocks of the file are not those of the piece')
words = [w[start:] + w[:start] for w in words]
where = {}
for s, kind, p in at:
    if kind == 'Glue': where.setdefault(s, tuple(v + d for v, d in zip(p, by)))
WARM, CYCLES, slot = 8, 8, lambda w: ''.join('m' if w[t] == '1' else 'w' for t in range(0, C, 2))
def drive(cycles):
    with open(os.path.join(out, 'drive.txt'), 'w', newline='\n') as f:
        for t in range(0, C * cycles, 2):
            for s in sorted(outside):
                if words[s][t % C] == '1': x, y, z = where[s]; f.write(f"{t} {x + t // C * words[s].count('1') + words[s][:t % C].count('1')} {y} {z} {loads[s]}\n")
# The builder writes every piston at rest; after some cycles all are as they are in flight.
drive(WARM); run = subprocess.run([os.path.join(ROOT, 'target', 'release', 'extension-prescribe.exe'), file, str(C * WARM), os.path.join(out, 'drive.txt'), 'before', '--save', file], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
if run.returncode: sys.exit('it stops: ' + run.stderr)
now = {tuple(c) for c, b in fastflyer.Flyer.load(file).blocks() if b.kind in (fastflyer.Kind.SLIME, fastflyer.Kind.HONEY)}
by = [a - b for a, b in zip(low(now), low(glue))]  # a file is saved near where it began, whole chunks back
if {tuple(v + d for v, d in zip(p, by)) for p in glue} != now: sys.exit('after some cycles it has another shape')
where = {s: tuple(v + d for v, d in zip(p, by)) for s, p in where.items()}; drive(CYCLES)
ports = []
# A piston may ride a block further or less far every other cycle, so only the segments have to come back to exactly their places, which the ports say; everything stays within two blocks of the start.
every = [tuple(c) for c, b in fastflyer.Flyer.load(file).blocks()]
for s, w in enumerate(words):
    port = dict(name=f's{s}', role='input' if s in outside else 'output', at=list(where[s]), word=slot(w))
    if s in outside: port.update(baseline_load=[loads[s] if m == 'm' else None for m in slot(w)], spare_load=[0 if m == 'm' else None for m in slot(w)])
    ports.append(port)
print(f'push limit {need}; outside {sorted(outside)}; loads {loads}')
for order in ('before_natural', 'after_natural', 'interleaved'):
    path = os.path.join(out, order + '.json')
    json.dump(dict(version=1, name=os.path.basename(out.rstrip('/')) + '-' + order, flyer='candidate.flyer', prescribed_script='drive.txt', prescribed_order=order, period_ticks=C, advance=words[0].count('1'), cycles=CYCLES, recurrence='bounded', boundary_envelope=dict(min=[v - 2 for v in low(every)], max=[max(p[k] for p in every) + 2 for k in range(3)]), ports=ports), open(path, 'w'), indent=1)
    run = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'extension_contract.py'), path, '--samples'], capture_output=True, text=True)
    print(order, (run.stdout + run.stderr).strip()[-400:])
