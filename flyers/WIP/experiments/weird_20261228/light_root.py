"""breed.py with roots that push little: light_root.py EXE OUT MINUTES JOBS --speed MOVES/CYCLE [--gives 2] [--twins] [START..]  (START before the options)
A root (only pulled) that gives push 3 was below 14 only once at 3.33 bps, in 114,000 builds; with push 2 it is more often at 13. So here no root ever gives more than --gives pushes, and its child gets the other moves from pullers.
--twins: only flyers of two equal halves (copies.py); a START that is too heavy at the root is still used, its children have to be right."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import breed, copies, graphs
class Light:
    gives = 2
    def fine(self, inner):
        pushed = {v for (v, _), (how, _) in inner[1].items() if how == 'push'}; given = [s for how, s in inner[1].values() if how == 'push']
        return all(given.count(r) <= self.gives for r in range(len(inner[0])) if r not in pushed)
    def child(self, inner, rng, loads):
        for _ in range(20):
            new = super().child(inner, rng, loads)
            if new and self.fine(new): return new
    def tree(self, size, rng, splits):
        """The root, and an ordinary tree on top of its only child."""
        nodes = super().tree(size - 1, rng, splits)
        if not nodes: return None
        can = [r for r in range(len(self.words)) if 0 < len(self.by['push'][r, nodes[0][0]]) <= self.gives]
        return can and [(rng.choice([r for r in can if r in self.plain] or can), None)] + [(w, 0 if p is None else p + 1) for w, p in nodes]
    def design(self, size, rng):
        made = super().design(size, rng); return made if made and self.fine(made[0]) else None
if __name__ == '__main__':
    argv = sys.argv[1:]
    base = graphs.Space
    if '--twins' in argv: argv.remove('--twins'); base = copies.Copies; base.many = 2,
    if '--gives' in argv: i = argv.index('--gives'); Light.gives = int(argv[i + 1]); del argv[i:i + 2]
    sys.argv = [sys.argv[0], *argv]; graphs.Space = type('LightRoot', (Light, base), {}); breed.main()
