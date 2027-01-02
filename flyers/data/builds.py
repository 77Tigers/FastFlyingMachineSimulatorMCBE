"""One database of everything that was ever built: which graph, how, and what came out. SQLite, so any tool can ask it.
builds.py add LOG..   reads logs of builds (.jsonl or .jsonl.gz, all formats that we have had) into flyers/data/builds.sqlite; what is there already is left out, so it can be run again
builds.py show        what is in there, per speed
The database itself is not in git (it can be made again from the logs); small packed logs are. From Python: `Builds().rows(speed=3.33)` gives (graph, loads, how) with graph = (words, {(victim, kind, source): moves}).
Tables: graphs(id, shape, moves, cycle, speed, segments, words, arrows), builds(graph, loads, pl, how, steps, seconds, parent, source). `words` is null when only the arrows are known. `shape` is the same for graphs that only differ in the order of their segments or in when the clock starts.
`loads` is in the order of the segments of the graph, but where `how` ends in '?', there only the set of loads is sure."""
import collections, gzip, hashlib, json, os, re, sqlite3, sys
here = os.path.dirname(os.path.abspath(__file__)); PATH = os.path.join(here, 'builds.sqlite')
def shape(words, arrows, n):
    """Segments are told apart by what is around them, step by step; the clock starts where that gives the first text."""
    def at(turn):
        c = [words[i][turn:] + words[i][:turn] if words else '' for i in range(n)]
        for _ in range(4):
            near = [[] for _ in range(n)]
            for (v, k, s), m in arrows.items(): near[v].append(('by', k, m, c[s])); near[s].append(('to', k, m, c[v]))
            c = [hashlib.md5(repr((c[i], sorted(near[i]))).encode()).hexdigest()[:12] for i in range(n)]
        return hashlib.md5(repr(sorted(c)).encode()).hexdigest()
    if not words: return at(0)
    first = [sorted(w[t:] + w[:t] for w in words) for t in range(len(words[0]))]; return min(at(t) for t, f in enumerate(first) if f == min(first))
def graph_of(r):
    """(words or None, arrows, moves, cycle) from any of the formats, or None."""
    t = next((x for x in (r.get('text'), r.get('graph')) if isinstance(x, str) and ('arrow' in x or x.startswith('[['))), None);  # in many logs `graph` is only a name
    w, a = r.get('words') or r.get('w'), r.get('arrows') or r.get('a')
    if w and a and not isinstance(a[0], str): arrows = {}; [arrows.__setitem__((int(v), k, int(s)), arrows.get((int(v), k, int(s)), 0) + c) for v, k, s, c in a]; return list(w), arrows, w[0].count('1'), len(w[0])
    if a and isinstance(a[0], str) and '>' in a[0] + '<' and r.get('cycle'):  # like "C<A 1", as on the page; the segments by their names
        P = [re.match(r'(\w+)([<>])(\w+) ([\d.]+)$', x) for x in a]
        if not all(P): return None
        names = sorted({n for p in P for n in (p[1], p[3])}, key=lambda n: (len(n), n)); arrows = {(names.index(p[3]), 'push' if p[2] == '>' else 'pull', names.index(p[1])): float(p[4]) for p in P}; got = collections.Counter()
        for (v, _, _), m in arrows.items(): got[v] += m
        return None, arrows, max(got.values()), r['cycle']
    if not isinstance(t, str): return None
    if t.startswith('[['):  # half of a doubled graph (grow.py)
        starts, jobs = json.loads(t); n = len(starts); word = lambda s: ''.join('1' if (x - s) % 12 in (0, 2, 4, 6) else '0' for x in range(12)); arrows = {}
        for c in (0, 1):
            for v, j in enumerate(jobs):
                for k, s, twin, m in j: arrows[v + n * c, k, s + n * (c ^ twin)] = m
        return [word(s) for s in starts * 2], arrows, 4, 12
    L = [l.split() for l in t.splitlines() if l.strip()]
    if any(p[0] == 'dot' for p in L) or not any(p[0] == 'arrow' for p in L): return None
    words = [p[1] for p in L if p[0] == 'word'] or None; head = next((p for p in L if p[0] == 'graph'), None)
    try: arrows = {(int(p[1]), p[2], int(p[3])): float(p[4]) for p in L if p[0] == 'arrow'}
    except (ValueError, IndexError): return None
    if words: return words, arrows, words[0].count('1'), len(words[0])
    return (None, arrows, float(head[2]), int(head[3])) if head else None
def from_here(path):
    """The path from the folder of the flyers, or all of it if that is on another drive of Windows."""
    try: return os.path.relpath(path, os.path.join(here, '..'))
    except ValueError: return os.path.abspath(path)
class Builds:
    def __init__(self, path=PATH):
        self.db = sqlite3.connect(path); self.db.executescript('''create table if not exists graphs(id integer primary key, shape text, moves real, cycle integer, speed real, segments integer, words text, arrows text, unique(words, arrows));
create table if not exists builds(graph integer, loads text, pl integer, how text, steps integer, seconds real, parent text, source text, line integer, unique(source, line, loads)); create index if not exists by_graph on builds(graph); create index if not exists by_speed on graphs(speed);''')
    def graph(self, words, arrows, moves, cycle):
        n = 1 + max(max(v, s) for v, _, s in arrows); a = json.dumps(sorted([v, k, s, int(m) if m == int(m) else m] for (v, k, s), m in arrows.items())); w = ' '.join(words) if words else ''
        got = self.db.execute('select id from graphs where words = ? and arrows = ?', (w, a)).fetchone()
        return got[0] if got else self.db.execute('insert into graphs(shape, moves, cycle, speed, segments, words, arrows) values (?,?,?,?,?,?,?)', (shape(words, arrows, n), moves, cycle, round(10 * moves / cycle, 2), len(words) if words else n, w, a)).lastrowid
    def add(self, words, arrows, loads, how='', steps=None, seconds=None, parent=None, source='', line=0, moves=None, cycle=None):
        g = self.graph(words, arrows, moves or words[0].count('1'), cycle or len(words[0])); return self.db.execute('insert or ignore into builds values (?,?,?,?,?,?,?,?,?)', (g, json.dumps(loads), max(loads), how, steps, seconds, parent, source, line)).rowcount
    def read(self, path):
        name = os.path.basename(path)[:-3] if path.endswith('.gz') else from_here(path).replace('\\', '/').replace('WIP/experiments/', '').replace('/out/', '/').replace('/', '__'); new = left = 0
        with gzip.open(path, 'rt', encoding='utf8') if path.endswith('.gz') else open(path, encoding='utf8') as lines:
            for i, l in enumerate(lines):
                try: r = json.loads(l)
                except json.JSONDecodeError: continue
                g = graph_of(r) if isinstance(r, dict) else None; loads = r.get('loads') if isinstance(r, dict) else None
                # In the files of the estimate (they have `expected` or `est`) `loads` are what it said, and what was built is only known as `pl` or `built`. Builds of a search have both, and how many steps they took.
                if g and g[0] and {x for v, _, y in g[1] for x in (v, y)} != set(range(len(g[0]))): g = None  # not the graph of these words
                if not g or not loads or 'expected' in r and 'steps' not in r or 'est' in r and 'pl' in r and not isinstance(r['est'], list): left += 1; continue
                for one in loads if isinstance(loads[0], list) else [loads]:
                    if len(one) != (len(g[0]) if g[0] else 1 + max(max(v, s) for v, _, s in g[1])): left += 1; continue
                    sure = not re.search(r'__l\d+__|__s\d__|__r\d__|hood', name) and r.get('same', True) and g[0]; how = f"{r.get('how') or ''} {'stage ' + str(r.get('rung', r.get('stage'))) if r.get('rung', r.get('stage')) is not None else ''}".strip() + ('' if sure else '?'); new += self.add(*g[:2], one, how, r.get('steps'), r.get('seconds') or r.get('given'), json.dumps(p) if isinstance(p := r.get('parent') or r.get('of'), (list, dict)) else p, name, i, *g[2:])
        self.db.commit(); return new, left
    def rows(self, speed=None, words=True, sure=True):
        for w, a, l, h in self.db.execute('select words, arrows, loads, how from builds join graphs on graphs.id = builds.graph' + (' where abs(speed - ?) < .006' if speed else ''), (speed,) if speed else ()):
            if (w or not words) and not (sure and h.endswith('?')): yield ((w.split() if w else None, {(v, k, s): m for v, k, s, m in json.loads(a)}), json.loads(l), h)
if __name__ == '__main__':
    B = Builds()
    if sys.argv[1:2] == ['add']:
        for f in sys.argv[2:]: new, left = B.read(f); print(f'{new:6} new, {left:5} left out  {os.path.basename(f)}') if new or left else None
    print('speed   graphs  shapes  with timing  builds   PL from to'); [print(f'{s:5}  {a:7} {b:7} {c:12} {d:7}   {e} {f}') for s, a, b, c, d, e, f in B.db.execute("select speed, count(distinct graphs.id), count(distinct shape), count(distinct case when words != '' then graphs.id end), count(*), min(pl), max(pl) from graphs join builds on graphs.id = builds.graph group by speed order by count(*) desc limit 14")]
    print('in all', B.db.execute('select count(*) from graphs').fetchone()[0], 'graphs,', B.db.execute('select count(*) from builds').fetchone()[0], 'builds,', os.path.getsize(PATH) // 2 ** 20, 'MB')
