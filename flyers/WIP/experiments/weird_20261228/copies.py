"""Flyers of several copies of one unit, each some ticks later than the one beside it, that give each other the start times that they lack: breed.py with other graphs. copies.py EXE OUT MINUTES JOBS --speed MOVES/CYCLE [--copies 2,3,4,6] [--onward] [--plain: any graph] [START..]  (START before the options)
Everything that changes changes in all copies. A unit is a tree of pushes (its root is only pulled)."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import breed, graphs, next_step
class Copies(graphs.Space):
    """Folding, changing and dressing copies is in tools/graphs.py by now (28 December); here only so many copies as in `many`, also at the same time."""
    many = 2, 3, 4, 6
    def design(self, size, rng):
        k = rng.choice(self.many); d = rng.choice([d for d in range(0, self.cycle, 2) if k * d % self.cycle == 0]); p = max(1, round(size / k)); nodes = self.tree(p, rng, graphs.some(rng, p / 10)); made = nodes and self.dress(nodes, k, d)
        return made and (self.unfold(k, d, made[0]), k * made[1])
class Onward(breed.Search):
    """Only goes on from the blocks of flyers that are there (`change` and `on`), by the same score."""
    def choose(self, left):
        always, pace = self.learned.seconds; found = -1, None, None, None; pool = [k for k in self.known.values() if k.flyer and k.inner and (not isinstance(self.space, Copies) or self.space.fold(k.inner)[0] > 1)]; steps = next_step.REFERENCE // 9
        while always + pace * steps * next_step.USUAL / 1e6 < left:
            for kind in breed.ONWARD:
                score = self.onward.gains(kind, steps, [k.level - self.best for k in pool], [k.own[kind] for k in pool], [k.busy for k in pool]) / (always + pace * steps * next_step.USUAL / 1e6) / [1 + self.nothing[kind, k.name] for k in pool]
                best = max(range(len(pool)), key=lambda i: (score[i], self.rng.random())); found = max(found, (float(score[best]), kind, steps, pool[best]), key=lambda one: one[0])
            steps *= 3
        return found
if __name__ == '__main__':
    argv = sys.argv[1:]
    if '--copies' in argv: i = argv.index('--copies'); Copies.many = tuple(map(int, argv[i + 1].split(','))); del argv[i:i + 2]
    if '--onward' in argv: argv.remove('--onward'); breed.Search = Onward
    plain = '--plain' in argv; plain and argv.remove('--plain'); sys.argv = [sys.argv[0], *argv]
    if not plain: graphs.Space = Copies
    breed.main()
