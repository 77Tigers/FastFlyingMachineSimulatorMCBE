"""Build + simulate candidates i0..i1 of a pickle (loadhist 1200 ticks, limit L); <= 5 s per call."""
import sys, pickle, subprocess, time
sys.path.insert(0, '.')
from build import build
ok = pickle.load(open(sys.argv[1], 'rb')); i0, i1, L = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
t0 = time.time(); files = []
for i in range(i0, min(i1, len(ok))):
    try: build(ok[i], f'cf/c{i}.flyer', L); files.append(f'cf/c{i}.flyer')
    except AssertionError as e: print(i, 'build', e)
    if time.time() - t0 > 2.5: break
out = subprocess.run(['../../../../../target/release/loadhist', '1200', '120', str(L)] + files, capture_output=True, text=True, timeout=4).stdout
for l in out.split('\n')[1:]:
    if l: print(l[:90])
print('%.1fs' % (time.time() - t0))
