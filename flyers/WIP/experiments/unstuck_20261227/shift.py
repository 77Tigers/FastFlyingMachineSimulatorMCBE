"""3 and 4: flyers that changes without heat no longer make lighter: does moving a group by one block find a way on?   shift.py STEPS SHARE HEAT TRIES
First 40,000 placements without heat (saved as out/stuck/G_S.flyer), then STEPS more: only the usual changes, or SHARE of 1000 turns a shift of one segment, of a group by chance, or of a group from the springs."""
import sys; from lab import *; import groups
def stuck(g):
    os.makedirs(f'{OUT}/stuck', exist_ok=True); return run('stuck', [([g, s], g, flyer(g, s), ['--phases', '40000:0:0', '--growth', '1.6,1.6', '--seed', 77 + s, '--last', f'{OUT}/stuck/{g}_{s}.flyer']) for s in starts(g)])
KINDS = dict(usual=None, one=groups.one, chance=groups.chance, springs=groups.springs)
if __name__ == '__main__':
    steps, share, heat, tries = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
    for g in GRAPHS:
        stuck(g); key = lambda k, s, t: [g, k, s, t, steps, share, heat]
        got = run('shift', [(key(k, s, t), g, f'{OUT}/stuck/{g}_{s}.flyer', ['--phases', f'{steps}:{heat}:0', '--growth', '1.6,1.6', '--seed', 1000 * t + s] + (['--shift', share, '--groups', groups.text(f(g))] if f else [])) for k, f in KINDS.items() for s in starts(g) for t in range(tries)])
        base = {}
        for k in KINDS:
            r = [x for x in got if x['key'][1] == k and 'begin' in x]; gain = [(x['key'][2], weight(x['end']) - weight(x['begin'])) for x in r]; pl = per_start([(x['key'][2], level(x['best']) - level(x['begin'])) for x in r]); m = per_start(gain)
            d = {s: np.mean([v for q, v in gain if q == s]) for s, _ in gain}; base = base or d; diff = err([d[s] - base[s] for s in d if s in base])
            did = np.sum([x['did'].get('shift', [0] * 5) for x in r], axis=0); part = did[4] / sum(x['steps'] for x in r)
            print(f'{g:4} heat {heat} {k:8} weight {m[0]:+.3f} +- {m[1]:.3f}, against usual {diff[0]:+.3f} +- {diff[1]:.3f} | level of the best {pl[0]:+.2f} +- {pl[1]:.2f} | shifts {did[0]}, taken {100 * did[1] / max(did[0], 1):.1f}%, lighter {100 * did[3] / max(did[0], 1):.2f}%, {part:.0%} of the placements', flush=True)
