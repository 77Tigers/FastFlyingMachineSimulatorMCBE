"""Writes the core of three with a second strand in front, of mmmwmw segments (second_pull.py: such a one can pull the third move of a mmmmww segment without reach). two_strands.py > ARGS, one NAME=GRAPH per line for designs.py.
kSTART_LENGTH: the strand hangs on START (R, Q or P: A0, A4, A2). Each mmmwmw segment is pushed three times by the one before and pulled once by the next; the last one is pulled by the mmmmww strand."""
back = {'R': 0, 'Q': 4, 'P': 2}; order = 'RQP'
def graph(start=None, length=0):
    helix = 3; seg = [f'{n}:A{k}' for n, k in back.items()]; pulls = {n: [('abc'[i], 1)] for i, n in enumerate(order)}; arrows = ['R p a 4', 'a p b 4', 'b p c 4']; own = 'abc'
    seg += ['a:A4', 'b:A2', 'c:A0']; strand = []
    if start:
        at = order.index(start); names = [order[(at + i) % 3] for i in range(length)]; need = (at + length - 1) + 2  # the mmmmww strand: number i (a is 1) starts 2 i slots earlier
        for i in range(4, need + 1): n = 'abcdefgh'[i - 1]; seg.append(f'{n}:A{(-2 * i) % 6}'); arrows.append(f"{'abcdefgh'[i - 2]} p {n} 4")
        before = start
        for i, n in enumerate(names):
            k = f'k{i + 1}'; seg.append(f'{k}:K{(back[start] - 2 * (i + 1)) % 6}'); arrows += [f'{before} p {k} 3', f'{k} l {n} 1']; pulls[n].append((k, 1)); before = k
            arrows.append(f"{f'k{i + 2}' if i + 1 < length else 'abcdefgh'[need - 1]} l {k} 1")
    arrows += [f'{s} p {v} {4 - len(pulls[v])}' for s, v in (('P', 'R'), ('Q', 'P'), ('R', 'Q'))] + [f'{n} l {v} 1' for n, v in zip('abc', order)]
    return ' '.join(seg) + '; ' + ', '.join(arrows)
if __name__ == '__main__':
    print('helix=' + graph())
    for s in order:
        for n in (1, 2, 3): print(f'k{s}_{n}=' + graph(s, n))
