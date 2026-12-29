"""Everything below the next push limit counts (nearly) the same: floor.py EXE FLYER FIRST STEPS SEEDS JOBS FLOOR..: the FIRST segments closest to the back, their movers outside (as seed_only.py), with an EXE built with floor.patch. FLOOR: `no` is the builder as it is; `MARGIN,LOW`: in every one of the 8 rounds blocks up to (PL now - 1 - MARGIN) cost only the part LOW; with `@pick` only when it picks where to work, with `@rest` only in everything else (where pieces go and what is accepted). FIRST 0: the whole flyer. SEEDS: 0-28. Lines go to out/crystal/floor.jsonl."""
import concurrent.futures, json, os, sys
arg = sys.argv; first, steps, jobs = int(arg[3]), int(arg[4]), int(arg[6]); begin, end = map(int, arg[5].split('-')); kinds = arg[7:]
sys.argv = [arg[0], arg[1], arg[2], str(first or 7), '1', '1', '1', '1']; sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import crystal; from crystal import graphs, next_step
text, names = crystal.piece(crystal.order[:first]) if first else (graphs.text((crystal.words, crystal.arrows)), crystal.order); size = first or crystal.n
level = lambda l: round(next_step.level(l), 2); print(size, 'segments, in the flyer that exists', level([crystal.loads[v] for v in names[:size]]))
for kind in kinds:
    os.environ.pop('FLOOR', None); os.environ['FLOOR_AT'] = kind.partition('@')[2]
    if kind != 'no': os.environ['FLOOR'] = kind.partition('@')[0]
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        some = [l[:size] for l, _ in pool.map(lambda s: crystal.run(text, steps, s // 2 * 8 + 2 + s % 2, f'{crystal.out}/floor_{size}_{kind.replace(",", "_").replace("@", "_")}_{s}'), range(begin, end)) if l]
    y = sorted(map(level, some)); pl = [max(l) for l in some]
    with open(f'{crystal.out}/floor.jsonl', 'a') as f: f.write(json.dumps(dict(flyer=os.path.basename(arg[2]), first=first, steps=steps, seeds=arg[5], floor=kind, loads=some)) + '\n')
    print(f'{kind:7} middle {y[len(y) // 2]:.2f} lightest', y[:4], '| PL:', {p: pl.count(p) for p in sorted(set(pl))}, flush=True)
