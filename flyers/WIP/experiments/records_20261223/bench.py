"""Which score gives lighter flyers? Every score builds the same graphs from scratch, with the same seeds and as many steps.
bench.py EXE GRAPHS OUT.jsonl FROM-TO SCORE...   GRAPHS: a folder of timing files. SCORE: what the exe reads in SCORE; `base` is the builder as it is. Goes on where OUT stopped.
bench.py OUT.jsonl   the table: PL compared with base over the same graphs and seeds, with its standard error (over graphs)."""
import collections, concurrent.futures, glob, json, os, re, statistics as st, subprocess, sys, threading

def table(out):
    pl = collections.defaultdict(dict)
    for one in map(json.loads, open(out)): pl[one['score']][one['graph'], one['seed']] = one['loads']
    for score, got in pl.items():
        both = [k for k in got if k in pl['base'] and got[k] and pl['base'][k]]
        by = collections.defaultdict(list)
        for k in both: by[k[0]].append((max(got[k]) - max(pl['base'][k]), sum(got[k]) / len(got[k]) - sum(pl['base'][k]) / len(got[k])))
        if len(by) < 2: continue
        d, m = ([st.mean(x[i] for x in v) for v in by.values()] for i in (0, 1))
        best = [min(max(got[k]) for k in both if k[0] == g) - min(max(pl['base'][k]) for k in both if k[0] == g) for g in by]
        print(f'{score:16} PL {st.mean(d):+.3f} +- {st.stdev(d) / len(d) ** .5:.3f}  best of the seeds {st.mean(best):+.2f}  mean load {st.mean(m):+.2f}  graphs better {sum(x < 0 for x in d)}, worse {sum(x > 0 for x in d)}  builds {len(both)}, failed {sum(not v for v in got.values())}')

def main(exe, graphs, out, seeds, *scores):
    done = {(o['score'], o['graph'], o['seed']) for o in map(json.loads, open(out))} if os.path.exists(out) else set()
    lock = threading.Lock()
    def run(job):
        score, graph, seed = job; name = f'{out}.{threading.get_ident()}.flyer'
        try:
            o = subprocess.run([exe, 'build', '--timing', graph, '--seed', str(seed), '-o', name], capture_output=True, text=True, timeout=90,
                               env=os.environ | {'SCORE': '' if score == 'base' else score}).stdout
        except subprocess.TimeoutExpired: o = ''
        found = re.search(r'loads \[(.*?)\], flies \(0', o)
        if os.path.exists(name): os.remove(name)
        with lock, open(out, 'a') as f:
            print(json.dumps(dict(score=score, graph=os.path.basename(graph), seed=seed, loads=[int(l) for l in found[1].split(',')] if found else None)), file=f)
    jobs = [(s, g, k) for k in range(*map(int, seeds.split('-'))) for g in sorted(glob.glob(graphs + '/*.txt')) for s in scores if (s, os.path.basename(g), k) not in done]
    with concurrent.futures.ThreadPoolExecutor(2) as pool: list(pool.map(run, jobs))
    table(out)

if __name__ == '__main__': main(*sys.argv[1:]) if len(sys.argv) > 2 else table(sys.argv[1])
