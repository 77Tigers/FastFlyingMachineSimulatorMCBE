"""Where the pistons of the loop stand along x, over all builds of a log: places.py LOG [LOW HIGH]   Planes behind the place where the hub is pushed: S pushed / brings at, arm pushed (pulled) / brings at. Kept in out/places.json"""
import sys, json, os, collections
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import view as V
from concurrent.futures import ThreadPoolExecutor
def look(f, hub, S, arm):
    w, W = V.world(f); P = V.pistons(w, W); g = lambda v, k, s: sorted(x for q, x, who, l in P if q.victim == v and q.sticky == k and s in who - {v}); c = lambda v, k: sorted(x + W.contact(q, q.roles[0]) for q, x, who, l in P if q.victim == v and q.sticky == k)
    return dict(Sin=c(S, False), Spull=c(S, True), Sout=g(arm, False, S), arm=c(arm, False), pull=c(arm, True), out=g(hub, False, arm), hub=c(hub, False))
if __name__ == '__main__':
    log = sys.argv[1]; lo, hi = map(float, sys.argv[2:4] or (-9, 9)); sys.argv[1:] = [os.path.dirname(log), '0', 'best/ten_segments_only_the_arm_at_17.flyer']; import share
    K = json.load(open('out/places.json')) if os.path.exists('out/places.json') else {}; todo = [(r, c) for r in share.R if (c := share.canon(r)) and lo <= c[4] <= hi and os.path.exists(r['file'])]
    def one(rc):
        r, c = rc
        if r['file'] not in K: K[r['file']] = look(r['file'], *c[:3])
    with ThreadPoolExecutor(5) as ex: list(ex.map(one, todo))
    json.dump(K, open('out/places.json', 'w')); T = collections.defaultdict(list)
    for r, c in todo:
        k = K[r['file']]; h = k['arm'][-1]; sh = lambda v: ' '.join(str(x - h) for x in v); T[f"S in {sh(k['Sin'])} | S brings {sh(k['Sout'])} | arm in {sh(k['arm'])} pull {sh(k['pull'])} | arm brings {sh(k['out'])} | hub in {sh(k['hub'])}"].append((sum(max(0, x - 14) for x in r['loads']), [r['loads'][i] for i in c[:3]]))
    print(len(todo), 'builds,', len(T), 'arrangements')
    for k, v in sorted(T.items(), key=lambda k: -len(k[1]))[:int(os.environ.get('TOP', 14))]: print(len(v), min(v), k)
