"""How light was each role ever, in any build at a speed? roles.py [SPEED] [HEAVIEST] [GOAL]   A role: who moves a segment (kind and how often per partner) and whom it moves. Only builds with no segment above HEAVIEST (16).
Prints per role the lightest load, how many segments had it, and the role. Shares of moves are whole numbers; how the numbers are found: the database of all builds (flyers/data/builds.py)."""
import collections, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'flyers/data'))
def roles(arrows, n):
    got, give = collections.defaultdict(list), collections.defaultdict(list)
    for (v, k, s), c in arrows.items(): got[v].append(f'{k} {c:g}'); give[s].append(f'{k} {c:g}')
    return [(', '.join(sorted(got[i])), ', '.join(sorted(give[i]))) for i in range(n)]
def table(speed, top):
    from builds import Builds
    best = {}
    for (words, arrows), loads, how in Builds().rows(speed=speed):
        if not loads or max(loads) > top or str(how).endswith('?'): continue
        for role, load in zip(roles(arrows, len(loads)), loads): b = best.setdefault(role, collections.Counter()); b[load] += 1
    return best
if __name__ == '__main__':
    speed, top = float(sys.argv[1]) if len(sys.argv) > 1 else 3.33, int(sys.argv[2]) if len(sys.argv) > 2 else 16; goal = int(sys.argv[3]) if len(sys.argv) > 3 else 13; best = table(speed, top); print(len(best), 'roles')
    for (got, give), c in sorted(best.items(), key=lambda x: -sum(x[1].values()))[:70]: n = sum(c.values()); print(f'{min(c):4g} {sum(x for l, x in c.items() if l <= goal) / n:6.0%} at {goal} or less of {n:7}   got: {got:34} gives: {give}')
