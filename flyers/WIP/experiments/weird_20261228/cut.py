"""A graph without some segments and all that they push: cut.py EXE LOG.jsonl FLYER_NAME SEGMENTS OUT MINUTES JOBS [--speed 4/12] [--steps N] [--again N]: 0 to 5 more segments at the front of the longest chain, and all of them are built as in helix.py."""
import helix, sys; from helix import graphs
import classes
arg, _ = helix.options(__doc__)
if __name__ == '__main__':
    exe, log, name, gone = sys.argv[1:5]; a = arg.parse_args([exe, *sys.argv[5:]]); a.exe = helix.os.path.abspath(exe); S = graphs.Space(a.exe, *map(int, a.speed.split('/')))
    r = next(r for r in graphs.rows_of(log) if r.get('flyer') == name); words, arrows = graphs.parse(r['text']); gone = set(map(int, gone.split(',')))
    while more := {v for (v, k, s) in arrows if k == 'push' and s in gone} - gone: gone |= more
    keep = [i for i in range(len(words)) if i not in gone]; new = {v: i for i, v in enumerate(keep)}
    if lost := [x for x in arrows if x[2] in gone and x[0] not in gone]: sys.exit(f'others need them: {lost}')
    g = [words[i] for i in keep], {(new[v], k, new[s]): n for (v, k, s), n in arrows.items() if v in new}; all_ = [(f'cut {classes.way(*g)}', g)]
    for i in range(1, 6):
        words, arrows = list(all_[-1][1][0]), dict(all_[-1][1][1]); pushes = {s for (v, k, s) in arrows if k == 'push'}; ends = [v for v in range(len(words)) if v not in pushes and classes.plain(words[v]) is not None]
        for e in ends[-1:]: w = next(S.words[x] for x in range(len(S.words)) if len(S.by['push'][S.number[words[e]], x]) == S.m); arrows[len(words), 'push', e] = S.m; words.append(w)
        all_.append((f'cut {classes.way(words, arrows)} and {i} more', (words, arrows)))
    helix.run(a, 'cut', all_)
