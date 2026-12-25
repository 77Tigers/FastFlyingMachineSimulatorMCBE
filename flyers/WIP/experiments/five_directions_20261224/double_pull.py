"""A loop with a helix in front whose segments pull the loop TWICE each (one_puller.py), of mmwmmw (G) or mmmwmw (K). double_pull.py > ARGS for designs.py.
KIND_LOOP_HELIX_PULLS_START: HELIX segments in front, each pulls its loop segment PULLS times; neighbours: no helix, the loop pulls itself."""
def graph(kind, loop, helix, pulls):
    turn = 3 if kind == 'G' else 6; seg, arrows, got = [], [], [0] * loop
    seg = [f'B{i}:{kind}{-i % turn}' for i in range(loop)] + [f'f{i}:{kind}{(-i - 1) % turn}' for i in range(helix)]
    for i in range(helix):
        arrows.append(f"{'B0' if i == 0 else f'f{i - 1}'} p f{i} 4")
        if i < loop: arrows.append(f'f{i} l B{i} {pulls}'); got[i] = pulls
    if not helix and pulls: arrows += [f'B{(i + 1) % loop} l B{i} {pulls}' for i in range(loop)]; got = [pulls] * loop
    arrows += [f'B{(i - 1) % loop} p B{i} {4 - got[i]}' for i in range(loop)]
    return ' '.join(seg) + '; ' + ', '.join(arrows)
if __name__ == '__main__':
    for kind, loop in (('G', 3), ('G', 6), ('K', 6)):
        for helix, pulls in ((0, 0), (0, 2), (loop, 1), (loop, 2)) + (((3, 2),) if loop == 6 else ()): print(f'{kind}_{loop}_{helix}_{pulls}=' + graph(kind, loop, helix, pulls))
