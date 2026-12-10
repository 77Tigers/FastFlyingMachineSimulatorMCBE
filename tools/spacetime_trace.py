"""Compare a spacetime design (tools/spacetime.py, pickled) with the prescribed-input simulation of its export.

Runs target/release/extension-prescribe on OUT/candidate.flyer + OUT/drive.txt (as written by
spacetime_contract.export) and, at the start of every slot (tick 2t), checks that every body cell and every piston
of the model is where the model puts it, with the right block kind; prints the first mismatches per tick and the
blocks around them, with model names.
usage: python tools/spacetime_trace.py DESIGN.pkl OUT_DIR [before|after] [--ticks N] [--max K]"""
import sys, json, pickle, subprocess, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import spacetime
from spacetime import nb, sx
from spacetime_contract import _shift
from fastflyer import Block, Kind

def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    d = pickle.load(open(a[0], 'rb')); out = pathlib.Path(a[1]); order = a[2] if len(a) > 2 else 'before'
    ticks = int(sys.argv[sys.argv.index('--ticks') + 1]) if '--ticks' in sys.argv else 36
    K = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 8
    sh = _shift(d.to_flyer(0))
    mv = lambda p: (p[0] + sh[0], p[1] + sh[1], p[2] + sh[2])
    exe = HERE.parent / 'target' / 'release' / 'extension-prescribe.exe'
    if not exe.is_file(): exe = exe.with_suffix('')
    r = subprocess.run([str(exe), str(out / 'candidate.flyer'), str(ticks), str(out / 'drive.txt'), order],
                       capture_output=True, text=True)
    lines = [json.loads(l) for l in r.stdout.splitlines() if l.startswith('{')]
    if not lines: print(r.stdout[-800:], r.stderr[-800:]); return
    P = d.instantiate()
    for L in lines:
        tick = L['tick']
        if tick % 2: continue
        t = (tick // 2) % 6; cyc = tick // 12
        cells = {tuple(c[:3]): Block.decode(c[3]) for c in L['trace']['initial']}
        occ, _ = d.state(P, t)
        names = {}
        for pos, it in occ.items():
            names[mv(sx(pos, 4 * cyc))] = it[1] + ':' + (it[2][0] if it[0] == 'B' else it[0])
        bad = []
        for pos, it in occ.items():
            q = mv(sx(pos, 4 * cyc)); b = cells.get(q)
            want = {'G': None, 'R': Kind.REDSTONE_BLOCK, 'O': Kind.OBSERVER}.get(it[2][0]) if it[0] == 'B' else (Kind.PISTON if it[0] == 'P' else Kind.PISTON_ARM)
            if it[0] == 'B' and it[2][0] == 'G':
                want = Kind.SLIME if d.bodies[it[1]].mat == 'S' else Kind.HONEY
            if b is None or b.kind != want: bad.append((q, it[1], want.name, b.kind.name if b else None))
        extra = [(q, b.kind.name) for q, b in cells.items() if q not in names]
        print(f'tick {tick} slot {t}: {len(bad)} model cells wrong, {len(extra)} sim blocks not in model')
        for x in bad[:K]: print('   wrong', x)
        for x in extra[:K]: print('   extra', x, 'near', sorted({names[n] for n in nb(x[0]) if n in names}))
        if bad or extra:
            if '--all' not in sys.argv: return

if __name__ == '__main__':
    main()
