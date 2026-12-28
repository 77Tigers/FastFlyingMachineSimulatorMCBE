"""Fronts of any number of ladders that take few pushes: bricks.py RULE TOTAL EXE OUT MINUTES JOBS --speed 4/12. RULE as in few.py (pushes per back segment), TOTAL: so many pushes at most from all back segments together.
The search is that of few.py for whole flyers, but what is built is only the front: every back segment keeps one pull by the front, and segments that something outside moves make its other three. The score is the level of the front alone; what the back weighs is in the log (`back`)."""
import os, shutil, subprocess, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import few, breed, graphs
TOTAL = int(sys.argv.pop(1)) if __name__ == '__main__' else 2


class Bricks(few.Few):
    def fits(self, inner):
        return sum(sum(to.values()) for to in few.given(inner[1]).values()) <= TOTAL

    def design(self, size, rng):
        one = super().design(size, rng)
        return one if one and self.fits(one[0]) else None

    def child(self, inner, rng, loads):
        new = super().child(inner, rng, loads)
        return new if new and self.fits(new) else None

    def piece(self, graph):
        """The front and its back segments, and those outside; and which ones are the back."""
        words, made = self.inner(graph); names, made = list(graph[0]), dict(made)
        backs = few.given(made)
        for v, to in backs.items():
            pulls = sorted((s not in to, t, s) for (x, t), (_, s) in made.items() if x == v)
            for _, t, _ in pulls[1:]:
                made[v, t] = 'pull', len(names)
                names.append(next(self.words[x] for x in self.plain if t in self.by['pull'][x, words[v]]))
        arrows = {}
        for (v, _), (kind, s) in made.items(): arrows[v, kind, s] = arrows.get((v, kind, s), 0) + 1
        return (names, arrows), set(backs)


SPACE = []
def build(exe, graph, steps, seed, path, builders=1, old=None, seconds=None):
    """As graphs.build, for the piece; its blocks go into PATH.flyer as text, as a piece does not fly."""
    if not SPACE: SPACE.append(Bricks(exe, 4, 12))
    (names, arrows), backs = SPACE[0].piece(graph)
    with open(path + '.t', 'w') as f: f.write(graphs.text((names, arrows)))
    if old: shutil.copy(old, path + '_old.txt')
    try:
        said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps * len(names) // 10), '--seed', str(seed), '--builders', '1', '-o', path + '.txt', *(['--from', path + '_old.txt'] if old else [])], capture_output=True, text=True, timeout=seconds).stdout
    finally:
        for end in ('.t', '_old.txt'):
            if os.path.exists(path + end): os.remove(path + end)
    loads = graphs.loads_in(said)
    if loads: os.replace(path + '.txt', path + '.flyer')
    return loads and [0 if v in backs else l for v, l in enumerate(loads[:len(graph[0])])]


graphs.Space, graphs.build = Bricks, build
if __name__ == '__main__': breed.main()
