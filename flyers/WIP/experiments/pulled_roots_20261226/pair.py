"""Designs by hand with a *mutual pair* at the back (NOTES.md, 14:30): pair.py EXE STEPS SEEDS JOBS OUT.jsonl MOVES:LENGTH[,LENGTH]..   MOVES 3, 4 or 5; LENGTH: of the ladders.
A root R that is only pulled needs another partner for every move. Here a helper P with a gap in its word pulls R once and pushes it twice, and R pushes P twice. All others are ladders: pushed by one, pulled back once by the next.
Slots: every 2nd tick, R begins at 0. A plain segment is called by its first slot. Compares with the best known graph of the speed, same steps and seeds."""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, *4 * ['..'], 'tools')); import graphs, next_step
BEST = {3: 'seven_blocks_from_9_3bps', 4: 'PL14_333', 5: 'one_block_from_18_357'}; HELPER = {3: '01011', 4: '011011', 5: '0111011'}
class Design:
    """add(name, word or first slot, {slots: (kind, source)}); a source may come later."""
    def __init__(self, space): self.s, self.h, self.names, self.words, self.made = space, space.cycle // 2, [], [], {}
    def add(self, name, word, made=None, by=None, back=None):
        """by: pushes all moves that `made` leaves. back: pulls the last one."""
        h, m = self.h, self.s.m; slots = [(word + k) % h for k in range(m)] if isinstance(word, int) else [t for t, c in enumerate(word) if c == '1']; made = dict(made or {})
        if back: made[slots[-1]] = ('pull', back)
        for t in slots: made.setdefault(t, ('push', by))
        self.names.append(name); self.words.append(self.s.number[''.join('10' if t in slots else '00' for t in range(h))]); self.made[name] = made; return name
    def ladder(self, name, first, by, n):
        """n more in front of `by`, the first one begins at slot `first`."""
        for i in range(n): self.add(f'{name}{i}', (first - 2 * i) % self.h, by=by if i == 0 else f'{name}{i - 1}', back=f'{name}{i + 1}' if i + 1 < n else None)
    def graph(self):
        n = self.names.index; made = {(n(v), 2 * t): (k, n(s)) for v, a in self.made.items() for t, (k, s) in a.items()}
        for (v, t), (k, s) in made.items(): assert t in self.s.by[k][self.words[s], self.words[v]], f'{self.names[s]} cannot {k} {self.names[v]} at {t // 2}'
        return self.s.graph((self.words, made))
def designs(m, space, length):
    P, found = HELPER[m], {}
    for back in (0, 1):  # is the core pulled back too?
        b = lambda who: who if back else None; tag = ' back' if back else ''
        if m == 3:
            d = Design(space); d.add('R', 0, {0: ('pull', 'A'), 1: ('push', 'P'), 2: ('push', 'P')}); d.add('P', P, {3: ('push', 'R'), 4: ('push', 'R'), 1: ('push', 'Q')}); d.add('Q', 3, by='R', back=b('A')); d.add('A', 1, by='Q', back='l0'); d.ladder('l', 4, 'A', length); found[f'pair{tag}'] = d
            d = Design(space); d.add('R', 0, {0: ('pull', 'A'), 1: ('pull', 'P'), 2: ('push', 'P')}); d.add('P', P, {3: ('push', 'R'), 4: ('push', 'R'), 1: ('push', 'Q')}); d.add('Q', 3, by='R', back=b('A')); d.add('A', 1, by='Q', back='l0'); d.ladder('l', 4, 'A', length); found[f'pair pulls{tag}'] = d
        if m == 5:
            for pulls in (0, 1):
                d = Design(space); d.add('R', 0, {0: ('pull', 'A'), 1: ('pull', 'P'), 2: ('pull', 'Q'), 3: ('push', 'P'), 4: ('pull', 'W') if pulls else ('push', 'P')}); d.add('P', P, {5: ('push', 'R'), 6: ('push', 'R'), 1: ('push', 'Q'), 2: ('push', 'Q'), 3: ('push', 'Q')}); d.add('W', 5, by='R', back=b('Q')); d.add('Q', 3, by='W', back=b('A')); d.add('A', 1, by='Q', back='l0'); d.ladder('l', 6, 'A', length); found[f'pair{" W pulls R" if pulls else ""}{tag}'] = d
        if m == 4:
            for pulls in (0, 1):
                d = Design(space); d.add('R', 0, {0: ('pull', 'A'), 1: ('pull', 'P') if pulls else ('push', 'P2') if 0 else ('pull', 'P'), 2: ('push', 'P'), 3: ('pull', 'D') if pulls else ('push', 'P')}); d.add('P', P, {4: ('push', 'R'), 5: ('push', 'R'), 1: ('push', 'Q'), 2: ('push', 'Q')})
                d.add('Q', 3, {5: ('push', 'P'), 0: ('push', 'P'), 3: ('pull', 'D'), 4: ('pull', 'B')}); d.add('A', 1, by='Q', back=b('B')); d.add('B', 5, by='A', back='l0'); d.ladder('l', 3, 'B', length); d.add('D', 4, by='R', back='k0'); d.ladder('k', 2, 'D', length); found[f'pair{" D pulls R" if pulls else ""}{tag}'] = d
    return {f'N{m} {k}, ladder {length}': d.graph() for k, d in found.items()}
def main():
    exe = os.path.abspath(sys.argv[1]); steps, seeds, jobs = map(int, sys.argv[2:5]); out = sys.argv[5]; os.makedirs(out + '_flyers', exist_ok=True); todo = {}; lock = threading.Lock(); got = {}
    for a in sys.argv[6:]:
        m, lengths = a.split(':'); m = int(m); space = graphs.Space(exe, m, 2 * m + 4); todo[f'N{m} best known'] = graphs.read(exe, os.path.join(here, 'best', BEST[m] + '.flyer'))
        for l in lengths.split(','): todo.update(designs(m, space, int(l)))
    def one(job):
        seed, name = job; g = todo[name]; path = os.path.join(out + '_flyers', name.replace(' ', '_').replace(',', '') + f'_{steps}_{seed}'); l = graphs.build(exe, g, steps, seed, path)
        with lock: got.setdefault(name, []).append(l); open(out, 'a').write(json.dumps(dict(name=name, moves=g[0][0].count('1'), cycle=len(g[0][0]), steps=steps, seed=seed, loads=l, text=graphs.text(g), flyer=os.path.basename(path) + '.flyer')) + '\n')
    with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, [(s, n) for s in range(1, seeds + 1) for n in todo]))
    for name in todo:
        l = sorted((x for x in got[name] if x), key=next_step.level); print(f'{name:40} {len(todo[name][0]):2} segments:', *(f'{next_step.level(x):.2f}' for x in l), '| lightest in order R P ..:', *(l[0] if l else ['nothing']))
if __name__ == '__main__': main()
