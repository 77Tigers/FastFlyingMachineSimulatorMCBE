"""Follows single builds: where on its way does the future of a flyer change? A build is stopped at many moments, and from each it goes on many times with other luck.
    follow.py run EXE OUT.jsonl GRAPH STEPS SEEDS MOMENTS BRANCHES    (seeds and moments with commas between; moment 2.5 is half way the third round; EXE knows MARK)
    follow.py show OUT.jsonl GRAPH [PICTURE.png]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs


def run(exe, out, file, steps, seeds, moments, branches):
    exe, file = os.path.abspath(exe), os.path.abspath(file)
    size = open(file).read().count('word')
    done = {(r['seed'], r['at'], r['branch']) for r in graphs.rows_of(out)} if os.path.exists(out) else set()

    def one(job):
        seed, at, branch = job
        said = subprocess.run([exe, 'build', '--timing', file, '--steps', str(int(steps) * size // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'MARK': str(at), 'BRANCH': str(branch), 'LEAN': '2.3'})
        lines = said.stderr.splitlines()
        blocks, light = (next((json.loads(x[n:]) for x in lines if x.startswith(k)), None) for k, n in (('BLOCKS', 7), ('LIGHTEST', 9)))
        with open(out, 'a') as f: f.write(json.dumps(dict(seed=seed, at=at, branch=branch, loads=graphs.loads_in(said.stdout), lightest=light, blocks=blocks if branch == 1 else None)) + '\n')
    # First a few of everything, so that a part of it is of use already.
    jobs = [(s, a, b) for b in range(1, int(branches) + 1) for s in map(int, seeds.split(',')) for a in map(float, moments.split(','))]
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, [j for j in jobs if j not in done]))


def show(out, file, picture=None):
    import numpy as np
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from checks import end
    from choices import flyer
    text, rows = open(file).read(), [r for r in graphs.rows_of(out) if r['loads']]
    seeds, moments = dict.fromkeys(r['seed'] for r in rows), sorted({r['at'] for r in rows})
    tracks, steps = {}, []
    for s in seeds:
        track, last = [], None
        for at in moments:
            here = [r for r in rows if (r['seed'], r['at']) == (s, at)]
            first = next((r for r in here if r['blocks']), None)
            if len(here) < 3 or not first: continue
            ends = np.array([end(r['loads']) for r in here])
            middle = np.array(flyer(dict(now=first['blocks'], text=text), 'now').middle, float); middle -= middle.mean(0)
            moved = float(np.linalg.norm(middle - last, axis=1).mean()) if last is not None else 0.0
            track.append((at, ends.mean(), ends.std(ddof=1) / len(ends) ** .5, end(first['blocks']['loads']), end(first['lightest']), moved, min(max(r['loads']) for r in here))); last = middle
        tracks[s] = track
        print(f'build {s}\n   moment  future        now    lightest  moved')
        for k, (at, f, e, now, light, moved, _) in enumerate(track):
            jump = ''
            if k:
                d, se = f - track[k - 1][1], np.hypot(e, track[k - 1][2]); steps.append((d, se, moved, light - track[k - 1][4])); jump = f'{d:+.2f} ({d / se:+.1f} errors)'
            print(f'   {at:4}  {f:6.2f} +- {e:.2f}  {now:6.2f}  {light:6.2f}  {moved:5.2f}  {jump}')
    d, se, moved, light = np.array(steps).T
    real = max(0, (d ** 2 - se ** 2).mean())
    print(f'{len(d)} steps: changes of {np.sqrt((d ** 2).mean()):.2f}, by luck of the few futures {np.sqrt((se ** 2).mean()):.2f}, so real {np.sqrt(real):.2f}; beyond 3 errors: {(abs(d / se) > 3).sum()}')
    print(f'the size of a change goes with how far segments moved by {np.corrcoef(abs(d), moved)[0, 1]:+.2f}; a change goes with that of the lightest so far by {np.corrcoef(d, light)[0, 1]:+.2f}')
    if picture:
        import matplotlib; matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams['font.family'] = 'Segoe UI'
        fig, axes = plt.subplots(1, len(tracks), figsize=(3.8 * len(tracks), 4.8), dpi=120, sharey=True, squeeze=False)
        for ax, (s, track) in zip(axes[0], tracks.items()):
            at, f, e = np.array(track)[:, :3].T
            ax.fill_between(at, f - 2 * e, f + 2 * e, color='#338ced', alpha=.2, lw=0, label='how sure that is')
            ax.plot(at, f, color='#0e3d7e', lw=2, marker='o', ms=6, label='where it will end (middle of its futures)')
            ax.set_title(f'build {s}', loc='left', fontsize=12, color='#191919'); ax.set_xlabel('rounds done, of 8', color='#666666', fontsize=11)
            ax.grid(axis='y', color='#ececec'); ax.set_axisbelow(True); ax.tick_params(length=0, colors='#666666')
            for x in ax.spines.values(): x.set_visible(False)
        axes[0][0].invert_yaxis(); axes[0][0].set_ylabel('weight (up is lighter)', color='#666666', fontsize=11)
        fig.suptitle('Where on its way does the future of a flyer change?', x=.01, ha='left', fontsize=16, fontweight='bold')
        fig.text(.01, .885, 'The same build, stopped at many moments; from each it went on many times with other luck. A flat line: nothing was decided there.', fontsize=10.5, color='#666666')
        fig.legend(*axes[0][0].get_legend_handles_labels(), loc='lower left', ncol=2, frameon=False, fontsize=10.5); fig.tight_layout(rect=(0, .06, 1, .88)); fig.savefig(picture)


if __name__ == '__main__': dict(run=run, show=show)[sys.argv[1]](*sys.argv[2:])
