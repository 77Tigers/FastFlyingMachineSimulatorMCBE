"""Many short builds of one graph from nothing, with how the 7 of the reach is shared: profiles.py FLYER OUT SECONDS STEPS SEED [JOBS]   All flyers stay in OUT; OUT/profiles.jsonl: loads and the reach of every push in the loop."""
import sys, os, json, time, threading, hunt, bank, reach, gclimb, family
from concurrent.futures import ThreadPoolExecutor
def profile(f):
    w, a, l, L, out = reach.look(f); r = {}
    for s in L:
        con, car = out[s]; c = sum(con['push']) / len(con['push'])
        for (v, k), x in car.items():
            if k == 'push' and v in L: r[s, v] = round(c - sum(x) / len(x), 1)
    return l, r
if __name__ == '__main__':
    f, out, seconds, steps, seed = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); os.makedirs(out, exist_ok=True); end = time.time() + seconds; w, a, l = bank.graph(f); lock = threading.Lock()
    def one(s):
        if time.time() > end: return
        p = f'{out}/s{s}.flyer'
        if hunt.build(w, a, steps, s, p):
            l, r = profile(p)
            with lock: open(out + '/profiles.jsonl', 'a').write(json.dumps(dict(file=p, loads=l, reach=[[*k, x] for k, x in sorted(r.items())])) + '\n')
    with ThreadPoolExecutor(int(sys.argv[6]) if sys.argv[6:] else 2) as ex: list(ex.map(one, range(seed, seed + 5000)))
    P = [json.loads(x) for x in open(out + '/profiles.jsonl')]; P.sort(key=lambda r: sum(max(0, x - 14) for x in r['loads'])); print(len(P), 'builds')
    for r in P[:14]: print(sum(max(0, x - 14) for x in r['loads']), r['loads'], sum(r['loads']), ' '.join(f'{s}>{v}:{x:g}' for s, v, x in r['reach']), os.path.basename(r['file']))
