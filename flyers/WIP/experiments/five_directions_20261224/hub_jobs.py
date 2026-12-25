"""When do the pistons of a job ride along? hub_jobs.py EXE   A mmmmww segment that moves in slots 0 to 3 brings a piston for another one. For every job: at which of its own four moves it has to carry that piston (nobody else moves then), and at
which it may (the other one moves too). Jobs that ride at different moves go well together in one segment."""
import sys, os, collections
import paper as P
P.exe = os.path.abspath(sys.argv[1]); inv = {v: k for k, v in P.NAMES.items()}; hub = inv['A0']; rows = collections.defaultdict(list)
for w, name in sorted(P.NAMES.items(), key=lambda x: x[1]):
    if w == hub: continue
    for t, kind, contact, ticks in P.options(w, hub):
        must = tuple(q // 2 for q, by in ticks if len(by) == 1 and by[0][0] == 's'); may = tuple(q // 2 for q, by in ticks if len(by) == 2)
        slot = [i for i in range(6) if w[(2 * i + 2 * int(name[1])) % 12] == '1'].index((t // 2 - int(name[1])) % 6) + 1
        rows[kind, tuple(sorted(must)), tuple(sorted(may))].append(f'{name} move {slot}')
for (kind, must, may), who in sorted(rows.items(), key=lambda r: (len(r[0][1]), r[0])): print(f'{kind}: must carry it at its moves {[m + 1 for m in must]}, may at {[m + 1 for m in may]}: {", ".join(dict.fromkeys(who))}')
