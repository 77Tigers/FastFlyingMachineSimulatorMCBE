"""breed.py that keeps to one way of getting all start times (see classes.py): one_way.py WAY EXE OUT MINUTES JOBS START.. --speed MOVES/CYCLE   WAY like "(1, 2, '4+3')": roots, halves, odd segments; None for any.
All flyers up to 14.6 at 3.33 bps have the same two ways, as every search runs there; this one looks at what another way can do. START: classes.py SPEED HEAVIEST WAY OUT.jsonl."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import breed, classes, graphs
class OneWay(graphs.Space):
    def child(self, inner, rng, loads):
        for _ in range(30):
            new = super().child(inner, rng, loads)
            if new and all(want in (None, is_) for want, is_ in zip(self.way, classes.way(*self.graph(new)))): return new
    def design(self, size, rng):
        """Nothing new comes out of nothing here: a start after five changes."""
        new = self.inner(rng.choice(self.starts))
        for _ in range(5): new = new and self.child(new, rng, None)
        return new and (new, rng.random())
if __name__ == '__main__': OneWay.way = eval(sys.argv.pop(1)); OneWay.starts = [graphs.parse(r['text']) for f in sys.argv if f.endswith('.jsonl') for r in graphs.rows_of(f)]; graphs.Space = OneWay; breed.main()
