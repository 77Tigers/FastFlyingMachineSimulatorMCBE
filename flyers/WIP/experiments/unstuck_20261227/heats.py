"""2: what does a steady heat do? STEPS placements at every heat, then 4,000 without: weight while hot, how much it goes up and down and how long it remembers, how far the segments go, and what is left after cooling at once.   heats.py STEPS HEAT.."""
import sys; import lab; from lab import *
lab.EXE = EXE.replace('gc-lab.exe', 'gc-lab3.exe'); EVERY = 200
def slim(r):
    t = r['trace']; far = [float(np.linalg.norm(moved(r['shapes'][0], x['shape']), axis=1).mean()) for x in t]
    return dict(begin=r['begin'], end=r['end'], best=r['best'], steps=r['steps'], did=r['did'], loads=[x['loads'] for x in t], far=[round(f, 2) for f in far])
def table(g, h, steps):
    r = [x for x in rows('heats') if x['key'][0] == g and x['key'][2:] == [h, steps] and 'begin' in x]; hot = steps // EVERY
    w = np.array([[weight(l) for l in x['loads'][hot // 2:hot]] for x in r]); own = w - w.mean(1, keepdims=True); tau = 0
    for k in range(1, w.shape[1] // 2):
        c = (own[:, k:] * own[:, :-k]).mean() / (own ** 2).mean()
        if c < 1 / np.e: break
        tau = k
    did = np.array([np.sum(list(x['did'].values()), axis=0) for x in r], float); gain = err([weight(x['end']) - weight(x['begin']) for x in r]); lev = err([level(x['end']) - level(x['begin']) for x in r])
    return dict(n=len(r), hot=w.mean(), swing=own.std(), between=w.mean(1).std(), tau=(tau + 1) * EVERY, taken=(did[:, 1] / did[:, 0]).mean(), far=np.mean([x['far'][hot - 1] for x in r]), gain=gain, level=lev, begin=np.mean([weight(x['begin']) for x in r]))
if __name__ == '__main__':
    steps, heats = int(sys.argv[1]), sys.argv[2:]
    for g in GRAPHS:
        run('heats', [([g, s, h, steps], g, flyer(g, s), ['--phases', f'{steps}:{h}:{h} 4000:0:0', '--growth', '1.6,1.6', '--every', EVERY, '--seed', s]) for h in heats for s in starts(g)], slim=slim)
        for h in heats: t = table(g, h, steps); print(f'{g:4} heat {h:>4}: hot {t["hot"] - t["begin"]:+.2f}, swings {t["swing"]:.2f}, between flyers {t["between"]:.2f}, remembers {t["tau"]:5d}, taken {t["taken"]:.0%}, {t["far"]:.1f} blocks | cooled at once: weight {t["gain"][0]:+.2f} +- {t["gain"][1]:.2f}, level {t["level"][0]:+.2f} +- {t["level"][1]:.2f}', flush=True)
