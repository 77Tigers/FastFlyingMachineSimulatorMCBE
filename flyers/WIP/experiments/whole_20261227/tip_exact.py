"""The exact solver on the front of a flyer: tip_exact.py FLYER HOT PL SECONDS [NEAR]: the tip and HOT segments per chain are free, everything else stays."""
import sys; from pieces import *
f, hot, pl, sec = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]; near = sys.argv[5] if len(sys.argv) > 5 else '2'; keep = {}; import pieces
old = pieces.piece; pieces.piece = lambda w, name: keep.update(name) or old(w, name); pair(f); free = ','.join(str(s) for s, (k, i) in keep.items() if i <= hot)
r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'exact_layout.py'), f, '--free', free, '--near', near, '--pl', pl, '--part', '--hard', '--lazy', '--relays', '--time', sec, '--jobs', '8', '--out', f'{f[:-6]}_exact{pl}.flyer', '--exe', EXE], capture_output=True, text=True); print(f, 'free', free, '|', (r.stdout + r.stderr)[-600:])
