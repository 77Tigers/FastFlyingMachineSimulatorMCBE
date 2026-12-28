"""Changes the graph and the blocks in turns, for any speed: evolve.py MOVES/CYCLE OUT MINUTES JOBS FLYER..
Two kinds of steps, both from a flyer that we have: `child`, one or a few moves of its graph are made by somebody else, or an end segment more or less, and the blocks stay as the start; `kick`, the same graph. Both go on with a bit of heat and then cold. A changed graph that ends a bit heavier goes on once more.
What decides is the score of tools/next_step.py: the level (`next_step.level`) that a step should gain below the best so far, per second. What steps of its kind did so far says how far a step goes from its start, and what steps from the same flyer really gained counts more, so nothing is tried forever.
OUT/log.jsonl has all steps with their graphs, OUT/N.flyer the light ones. The same command goes on with them."""
import collections, json, math, os, random, shutil, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
EXE = os.path.join(ROOT, 'target/release/graph-construct.exe'); LAB = os.path.join(ROOT, 'target/release/gc-lab16.exe'); WIDE, PRIOR, FAILED = .05, 6, 5.
KINDS = [(k, s, h) for k in ('child', 'kick') for s in (6000, 20000) for h in (.06, .12, .2)]
normal = lambda z: math.exp(-z * z / 2) / math.sqrt(2 * math.pi); under = lambda z: (1 + math.erf(z / math.sqrt(2))) / 2
def then(loads):
    """The level, and as a tie-break the level that is left when the heaviest are down to the next push limit: 11 10 10 is as far from PL10 as 11 10 10 10 10, but nearer to PL9."""
    level = next_step.level(loads); return level, next_step.level([min(l, max(loads) - 1) for l in loads])
gain = lambda room: room * under(room / WIDE) + WIDE * normal(room / WIDE)  # how much below the best, if it should end `room` below it, give or take WIDE
def heat(t, f, steps, hot, seed, out):
    """The loads of the lightest flyer on the way. If the last one is as light, that one: so it drifts, and does not stay at its start."""
    last = out[:-6] + 'z.flyer'; said = subprocess.run([LAB, 'lab', t, f, '--phases', f'{steps}:{hot}:0', '--growth', '1.6,1.6', '--shift', '20', '--seed', str(seed), '-o', out, '--last', last], capture_output=True, text=True).stdout; got = None
    if said.startswith('{') and os.path.exists(out):
        d = json.loads(said); got = d['best']
        if os.path.exists(last) and d['end'] and then(d['end']) <= then(got): os.replace(last, out); got = d['end']
    if os.path.exists(last): os.remove(last)
    return got
BANNED = os.environ.get('BANNED', '').split()  # cores (cores.py) that no graph may get
class Evolve:
    def __init__(self, space, out, seed):
        self.space, self.out, self.rng, self.lock = space, out, random.Random(seed), threading.Lock(); self.pool = {}; self.went = {k: collections.deque(maxlen=300) for k in KINDS}; self.took = {k: [1., 1.] for k in KINDS}; self.best, self.n, self.top = 99, 0, (99, 99)
        self.log = os.path.join(out, 'log.jsonl')
        for r in graphs.rows_of(self.log) if os.path.exists(self.log) else []: self.see(r)
    def add(self, name, flyer, loads):
        """One flyer per graph, the lightest."""
        level, rest = then(loads); old = self.pool.get(name)
        if old is None or (level, rest) <= (old['level'], old['rest']): self.pool[name] = dict(flyer=flyer, loads=loads, level=level, rest=rest, own=old['own'] if old and (level, rest) == (old['level'], old['rest']) else collections.defaultdict(list), busy=old['busy'] if old else 0)
        if (level, rest) < self.top:
            self.best, self.top = level, (level, rest); print(time.strftime('%H:%M'), f'n {self.n} level {level:.3f} then {rest:.3f} PL {max(loads)} segments {len(loads)}', sorted(loads, reverse=True), flyer, flush=True)
    def see(self, r):
        self.n = max(self.n, r['n']); kind = tuple(r['kind']); level = next_step.level(r['loads']) if r['loads'] else None; d = min(FAILED, level - r['from_level']) if level else FAILED
        self.went[kind].append(d); self.took[kind][0] += r['seconds']; self.took[kind][1] += 1
        if r['parent'] in self.pool: self.pool[r['parent']]['own'][kind[0]].append(d)
        if r['flyer']: self.add(r['graph'], r['flyer'], r['loads'])
    def choose(self):
        best = None; close = sorted(self.pool.items(), key=lambda x: (x[1]['level'], x[1]['rest']))[:60]; hist = {k: [round(d, 3) for d in v] for k, v in self.went.items()}; hist = {k: collections.Counter(v) for k, v in hist.items()}
        for name, p in close:
            room = self.best - p['level']
            for k in KINDS:
                own = p['own'][k[0]]; h = hist[k]; n = sum(h.values()); usual = (sum(c * max(0, room - d) for d, c in h.items()) + gain(room)) / (n + 1)
                mine = sum(max(0, room - d) for d in own); s = (PRIOR * usual + mine) / (PRIOR + len(own) + p['busy']) / (self.took[k][0] / self.took[k][1]) * self.rng.uniform(.7, 1)
                if best is None or s > best[0]: best = s, name, k
        return best[1:]
    def step(self):
        with self.lock:
            name, kind = self.choose(); p = self.pool[name]; p['busy'] += 1; self.n += 1; n = self.n; seed = self.rng.randrange(1 << 30); rng = random.Random(seed)
        began = time.time(); graph, loads = graphs.read(EXE, p['flyer']), p['loads']
        if kind[0] == 'child':
            if any(x >= len(graph[0]) for a in graph[1] for x in (a[0], a[2])): shutil.copy(p['flyer'], os.path.join(self.out, f'odd_{n}.flyer')); raise ValueError(f'a mover that is no segment, see odd_{n}.flyer')
            inner = self.space.inner(graph); new = None
            for _ in range(200):
                if inner and (new := self.space.child(inner, rng, loads)) and graphs.whole(self.space.graph(new)) and not (BANNED and __import__('cores').core(self.space, new) in BANNED): break
                new = None
            if not new: 
                with self.lock: p['busy'] -= 1; p['own']['child'].append(FAILED); return
            graph = self.space.graph(new)
        t, o = (os.path.join(self.out, f'{n}.{x}') for x in ('t', 'flyer')); open(t, 'w').write(graphs.text(graph)); got = heat(t, p['flyer'], kind[1], kind[2], seed % 10**6, o); level = next_step.level(got) if got else 99
        if self.best < level < self.best + 1.2 and level != p['level']:
            o2 = o[:-6] + 'b.flyer'; more = heat(t, o, 20000, .1, seed % 10**6 + 1, o2)
            if more and next_step.level(more) < level: got, level = more, next_step.level(more); os.replace(o2, o)
            elif os.path.exists(o2): os.remove(o2)
        with self.lock:
            p['busy'] -= 1; light = got and level < self.best + .6; r = dict(n=n, kind=kind, parent=name, from_level=p['level'], graph=str(n) if kind[0] == 'child' else name, text=graphs.text(graph), loads=got, seconds=time.time() - began, flyer=o if light else None); self.see(r); open(self.log, 'a').write(json.dumps(r) + '\n')
        os.remove(t)
        if not light and os.path.exists(o): os.remove(o)
if __name__ == '__main__':
    speed, out, minutes, jobs = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]); os.makedirs(out, exist_ok=True); s = Evolve(graphs.Space(EXE, *map(int, speed.split('/'))), out, int(time.time()))
    for f in sys.argv[5:]: g, loads = graphs.look(EXE, f); s.add(os.path.basename(f), f, loads)
    end = time.time() + 60 * minutes
    def work():
        while time.time() < end:
            try: s.step()
            except Exception as e: print('Error, goes on:', type(e).__name__, e, 'line', e.__traceback__.tb_next.tb_lineno, flush=True)
    ts = [threading.Thread(target=work) for _ in range(jobs)]; [t.start() for t in ts]; [t.join() for t in ts]
    kinds = collections.Counter(k[0] for k in s.went for _ in s.went[k]); print('done', s.n, 'steps,', len(s.pool), 'graphs', dict(kinds), 'levels', [round(p['level'], 2) for p in sorted(s.pool.values(), key=lambda p: p['level'])[:12]], flush=True)
