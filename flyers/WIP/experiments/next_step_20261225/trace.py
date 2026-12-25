"""One race of race.py step by step: trace.py STEPS.jsonl SPEED SECONDS SEED [PRICE]"""
import json, sys
import numpy as np
import os; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "joined_engines_20261225"))
import chances, race, screen as flyers
path, speed, seconds, seed = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]); price = float((sys.argv[5:] or [5])[0]) / 3600; rows = flyers.rows_of(path); guess = json.load(open(path[:-6] + '_guess.json'))
G = sorted({r['graph'] for r in rows if r['speed'] == speed}); belief = chances.learn([r for r in rows if r['speed'] != speed]); track = race.Track(rows, G, np.random.default_rng(seed)); w = race.by_score(price, belief)(G, guess, np.random.default_rng(seed)); now, best = 0, 99
while now < seconds:
    do = w.next(track); say = ' '.join(f'{g[:9]}: new {k[1]:.2f} old {min(k[2], 99):.2f}' for g, k in w.known.items())
    if do is None: break
    if do[0] == 'build': s, loads, t = track.build(do[1]); w.built(do[1], s, loads, t); what = f'new {do[1][:14]} {max(loads)}'
    else: f = do[1]; old = f[3].loads; loads, t = track.polish(f[0], f[1], f[2] + 1); w.polished(f, loads, t); what = f'polish {f[0][:14]} stage {f[2]}: {max(old)} -> {max(loads)}'
    now += t; best = min(best, max(loads)); print(f'{now:4.0f} s best {best} | {what:44} | {say}')
for g, G in w.G.items():
    if G.base: b = G.both(); print(f'{g[:30]:30} rate per second {np.exp(float((chances.RATE * b.sum(1)).sum())):.4f}, floor', {int(f): round(float(x), 2) for f, x in zip(G.floors(), b.sum(0)) if x > .03})
