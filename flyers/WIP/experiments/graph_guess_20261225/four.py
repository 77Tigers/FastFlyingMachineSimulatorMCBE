"""The loop of four: what do the ways to share the pushes and the pulls cost? Per way: builds, the least above 14, the lightest loop, the lightest arm. Arm: the A0 of the loop that both A2 push; hub: the A4 that pushes both."""
import glob, json, collections, sys, os, hunt, feats as F
from family import loops
T = collections.defaultdict(list)
for g in glob.glob(hunt.here + '/out/*/log.jsonl'):
    for x in open(g):
        r = json.loads(x); w, a = r['words'], r['arrows']; l = r.get('loads')
        if not l: continue
        L = loops(w, a)
        if len(L) != 1 or len(L[0]) != 4: continue
        L = L[0]; twin = [x for x in L if sum(w[y] == w[x] for y in L) == 2]
        if len(twin) != 2: continue
        turn = next((k for k in range(0, 12, 2) if F.NAMES[F.turned(w[twin[0]], k)] == 'A2'), None)
        if turn is None: continue
        nm = lambda x: F.NAMES[F.turned(w[x], turn)]; one = {nm(x): x for x in L if x not in twin}
        if set(one) != {'A0', 'A4'}: continue
        arm, hub = one['A0'], one['A4']; twin.sort(key=lambda x: -sum(c for v, k, s, c in a if s == x and v == arm and k == 'push'))
        def who(v, kind): return ' '.join(sorted(({arm: 'arm', hub: 'hub', twin[0]: 'P', twin[1]: 'Q'}.get(s, 'front-' + nm(s)) + str(c)) for q, k, s, c in a if q == v and k == kind)) or '-'
        T[f'arm pushed by {who(arm, "push")}, pulled by {who(arm, "pull")} | hub: {who(hub, "push")}, {who(hub, "pull")} | P: {who(twin[0], "push")}, {who(twin[0], "pull")} | Q: {who(twin[1], "push")}, {who(twin[1], "pull")}'].append((sum(max(0, y - 14) for y in l), sum(l[y] - 14 for y in L), [int(l[y]) for y in (arm, hub, *twin)], len(w)))
print(sum(map(len, T.values())), 'builds,', len(T), 'ways')
for k, v in sorted(T.items(), key=lambda x: min(x[1]))[:int(sys.argv[1])]: print(len(v), 'builds: above 14', min(v)[0], min(v)[2], 'of', min(v)[3], '; lightest loop', min(x[1] for x in v), '; lightest arm', min(x[2][0] for x in v), '|', k)
