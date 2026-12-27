"""The exact solver on one end of a flyer of single.py: single_exact.py FLYER front|back FREE PL SECONDS NEAR   FREE segments at that end are free, the others stay."""
import sys; from pieces import *
f, end, free, pl, sec, near = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]; said = subprocess.run([EXE, 'timing', f], capture_output=True, text=True).stdout; arrows = [(int(v), w, int(s), int(n)) for v, w, s, n in re.findall(r'^arrow (\d+) (\w+) (\d+) (\d+)', said, re.M)]
by = {}; [by.setdefault(v, []).append(s) for v, w, s, n in arrows if w == 'push']; line = [next(v for v, w, s, n in arrows if w == 'push' and n == 2)]
while by[line[-1]][0] not in line: line.append(by[line[-1]][0])
who = line[:free] if end == 'front' else line[-free:]; out = f'{f[:-6]}_{end}{pl}.flyer'
r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'exact_layout.py'), f, '--free', ','.join(map(str, who)), '--near', near, '--pl', pl, '--part', '--hard', '--lazy', '--relays', '--time', sec, '--jobs', '4', '--out', out, '--exe', EXE], capture_output=True, text=True); print(end, free, 'free, PL', pl, 'near', near, '|', ' '.join((r.stdout + r.stderr).split())[-230:], flush=True)
