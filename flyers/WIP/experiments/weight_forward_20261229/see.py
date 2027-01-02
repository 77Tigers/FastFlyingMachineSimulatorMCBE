"""A graph in words, back to front: see.py LOG BACK: the lightest build from that back."""
import collections, json, sys
import forward, graphs
def show(words, a, loads):
    S = graphs.Space(forward.EXE, len([c for c in words[0] if c == '1']), len(words[0])); inner = S.inner((words, {(v, k, s): c for v, k, s, c in a})); x = forward.places(inner, 1) if inner else [0] * len(words)
    for v in sorted(range(len(words)), key=lambda v: x[v]): print(f'  {v:2} load {loads[v]:2} {words[v]} at {x[v]:5.1f}  by', ' '.join(('<' if k == 'pull' else '>') + str(s) + 'x' + str(c) for w, k, s, c in sorted(a, key=lambda e: e[1]) if w == v))
if __name__ == '__main__':
    for back in sys.argv[2:]:
        r = min((r for r in map(json.loads, open(sys.argv[1])) if r['back'] == back and r['level']), key=lambda r: r['level']); print(back, r['level'], 'too many for 13:', sum(max(0, l - 13) for l in r['loads']), r['flyer']); show(r['words'], r['a'], r['loads'])
