"""Which places along x allow the arm and S to be light together? scan.py LOG OUT SECONDS EACH   (REACH=2,4.6: how far S reaches; BOX=2x4,3x3; JOBS=5; WITH=S or S,hub; PL=14)
For every arrangement in the log (that of the lightest builds first) pair.py; answers in OUT.jsonl, layouts in OUT_*.json"""
import sys, os, json, time, argparse, collections
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225'); import pair, view as V
def key(f, S):
    w, W = V.world(f); m = [p for p in V.pistons(w, W) if p[2] & set(S)]; x0 = min(p[1] for p in m); name = {s: i for i, s in enumerate(S)}
    return json.dumps(sorted([name.get(q.victim, 9), q.sticky, x - x0, sorted(name.get(s, 9) for s in who), [sorted(r.track.on) for r in q.roles]] for q, x, who, _ in m))
def one(j):
    f, S, box, sec, out, pl, k, info = j; o = argparse.Namespace(flyer=f, arm=S[0], others=','.join(map(str, S[1:])) or '-', seconds=sec, out=out + '_' + os.path.basename(f)[:-6], pl=pl, margin=1, ring=2, slide=[], off=[], each=1)
    s = pair.one((o, box, 1)); os.path.exists(o.out + '.txt') and os.remove(o.out + '.txt'); return dict(key=k, box=box, pl=pl, file=f, S=S, said=s.split(': ')[1], **info)
if __name__ == '__main__':
    log, out, sec, each = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); sys.argv[1:] = [os.path.dirname(log), '0', 'best/ten_segments_only_the_arm_at_17.flyer']; import share
    end = time.time() + sec; lo, hi = map(float, os.environ.get('REACH', '2,4.6').split(',')); pl = int(os.environ.get('PL', 14)); seen = {}; old = {(r['key'], r['box'], r['pl'], len(r['S'])) for r in map(json.loads, open(out + '.jsonl'))} if os.path.exists(out + '.jsonl') else set(); jobs = []
    for r in sorted(share.R, key=share.bad):
        c = share.canon(r)
        if not c or not lo <= c[4] <= hi or not os.path.exists(r['file']) or len(seen) >= int(os.environ.get('MOST', 40)): continue
        S = [c[2]] + [dict(S=c[1], hub=c[0])[x] for x in os.environ.get('WITH', 'S').split(',')]; k = key(r['file'], S)
        if k in seen: continue
        seen[k] = 1; jobs += [(r['file'], S, b, each, out, pl, k, dict(reach=c[3:], loads=[r['loads'][i] for i in c[:3]])) for b in os.environ.get('BOX', '2x4,3x3').split(',') if (k, b, pl, len(S)) not in old]
    print(len(seen), 'arrangements,', len(jobs), 'questions', flush=True); count = collections.Counter(); busy = set()
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 5))) as ex:
        while (jobs and time.time() < end) or busy:
            while jobs and len(busy) < ex._max_workers and time.time() < end: busy.add(ex.submit(one, jobs.pop(0)))
            done, busy = wait(busy, return_when=FIRST_COMPLETED)
            for d in done:
                r = d.result(); st = r['said'].split()[0]; count[st] += 1; open(out + '.jsonl', 'a').write(json.dumps(r) + '\n')
                if st in ('OPTIMAL', 'FEASIBLE'): print('FOUND', r['box'], r['reach'], r['said'], r['file'], flush=True)
    print(dict(count), len(jobs), 'left')
