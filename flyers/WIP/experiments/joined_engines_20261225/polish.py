"""Explores the best flyers of some folders: polish.py EXE SECONDS TOP HOW(same|keep|any) FOLDER|FLYER..  Best = fewest blocks above 14 per 9 segments, then the lightest. Results go beside them, NAME_HOW.flyer; those that exist are left alone."""
import glob, json, os, re, subprocess, sys
exe, seconds, top, how = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]; found = []
for f in [f for p in sys.argv[5:] for f in (glob.glob(p + '/*.flyer') if os.path.isdir(p) else [p])]:
    if re.search(r'_(same|keep|any|polished)\.flyer$', f): continue
    l = json.loads(subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout.splitlines()[0][6:]); found.append((sum(max(0, x - 14) for x in l) * 9 / len(l), sum(l) / len(l), f, l))
for _, _, f, l in sorted(found)[:top]:
    out = f.replace('.flyer', f'_{how}.flyer')
    if os.path.exists(out): continue
    said = subprocess.run([exe, 'explore', f, seconds, '1', out] + ([] if how == 'any' else ['--' + how]), capture_output=True, text=True).stdout; m = re.findall(r'loads \[(.*?)\]', said); r = [int(x) for x in m[-1].split(',')] if m else []
    over = lambda l: sum(max(0, x - 14) for x in l); print(f'{os.path.basename(f)}: {over(l)} -> {over(r)} too many, {sum(r)} of {14 * len(r)}: {sorted(r, reverse=True)}', flush=True)
