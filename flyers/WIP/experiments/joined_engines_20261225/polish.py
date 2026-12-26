"""Explores the best flyers of some folders, of any speed: polish.py EXE SECONDS TOP HOW(same|keep|any) FOLDER|FLYER..  Best = worth the lowest PL (`screen.worth`). Results go beside them, NAME_HOW.flyer; those that exist are left alone."""
import glob, os, re, subprocess, sys
import screen
exe, seconds, top, how = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]; found = []; loads = lambda said: (lambda m: [int(x) for x in m[-1].split(',')] if m else [])(re.findall(r'loads \[(.*?)\]', said))
for f in [f for p in sys.argv[5:] for f in (glob.glob(p + '/*.flyer') if os.path.isdir(p) else [p])]:
    if not re.search(r'_(same|keep|any|polished)\.flyer$', f): l = loads(subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout); found.append((screen.worth(l), f))
for old, f in sorted(found)[:top]:
    out = f.replace('.flyer', f'_{how}.flyer')
    if os.path.exists(out): continue
    l = loads(subprocess.run([exe, 'explore', f, seconds, '1', out] + ([] if how == 'any' else ['--' + how]), capture_output=True, text=True).stdout)
    if l: print(f'{os.path.basename(f)}: worth {old:.2f} -> {screen.worth(l):.2f}, PL {max(l)} {sorted(l, reverse=True)}', flush=True)
