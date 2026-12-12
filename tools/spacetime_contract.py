"""Export a tools/spacetime.py Design as an extension contract (inputs prescribed, outputs natural) and run it.

A Design describes bodies with move words; some of them (the *inputs*) have no hardware of their own in the
extension - their strokes are prescribed: every slot an input body moves, drive.txt pushes one of its glue cells +X
with a load cap.  The other bodies are *outputs*: their moves must come from the design's pistons.  The exporter
writes candidate.flyer (state at slot 0), drive.txt, before_natural.json / after_natural.json, then runs
tools/extension_contract.py on both orders (optionally the 80-sample gate).

    from spacetime_contract import export
    res = export(design, out_dir, inputs={'TA': cap, ...}, outputs=['P'], cycles=3, limit=PL, samples=False)

`res` maps order -> (passed, short message).  Coordinates in the files are the saved (normalised) coordinates.
"""
from __future__ import annotations
import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tools'))
from spacetime import sx


def _shift(flyer):
    coords = [p for p, _ in flyer.blocks()]
    mins = [min(c[i] for c in coords) for i in range(3)]
    return (-(mins[0] // 16) * 16, -mins[1], -(mins[2] // 16) * 16)


def _pick(body):
    """a glue cell of the body (lowest x, then y, z) used as its port / stroke anchor; a body without glue (a lone
    redstone block or observer) uses its lowest cell."""
    glue = sorted(p for p, k in body.cells.items() if k[0] == 'G')
    return glue[0] if glue else min(body.cells)


def export(d, out, inputs, outputs, cycles=3, limit=1000, samples=False, name='spacetime', period_slots=6,
           advance=4, run=True):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    f = d.to_flyer(0, limit=limit)
    sh = _shift(f)
    f.save(out / 'candidate.flyer')
    mv = lambda p: [p[0] + sh[0], p[1] + sh[1], p[2] + sh[2]]
    ports, rows = [], []
    for bname in list(inputs) + list(outputs):
        b = d.bodies[bname]
        a = _pick(b)
        word = ''.join('m' if x else 'w' for x in b.word)
        role = 'input' if bname in inputs else 'output'
        ports.append(dict(name=f'{bname}_{"in" if role == "input" else "out"}', role=role, at=mv(a), word=word))
        if role == 'input':
            for k in range(cycles):
                for t in range(period_slots):
                    if b.word[t]:
                        p = sx(a, b.D[t] + advance * k)
                        rows.append((2 * period_slots * k + 2 * t, *mv(p), inputs[bname]))
    rows.sort()
    (out / 'drive.txt').write_text(''.join(' '.join(map(str, r)) + '\n' for r in rows))
    res = {}
    for order in ('before_natural', 'after_natural'):
        c = dict(version=1, name=f'{name}-{order}', flyer='candidate.flyer', period_ticks=2 * period_slots,
                 advance=advance, cycles=cycles, recurrence='exact', prescribed_script='drive.txt',
                 prescribed_order=order, ports=ports)
        (out / f'{order}.json').write_text(json.dumps(c, indent=2))
        if run:
            cmd = [sys.executable, str(ROOT / 'tools' / 'extension_contract.py'), str(out / f'{order}.json'),
                   '--out', str(out / f'check_{order}.json')] + (['--samples'] if samples else [])
            r = subprocess.run(cmd, capture_output=True, text=True)
            txt = (r.stdout + r.stderr).strip()
            res[order] = (r.returncode == 0, txt[-600:])
    return res
