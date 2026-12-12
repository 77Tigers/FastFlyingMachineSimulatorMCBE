"""Remove one glue cell (singles) from the PL22 record's bodies and run loadhist at limit L (<= 5 s).
python trim1.py L [BODIES]   -> distance / failures / max load per removed cell."""
import sys, subprocess, time
sys.path.insert(0, '../../../../..'); sys.path.insert(0, '../../../../../tools')
from fastflyer import Flyer, Kind
from flyer_slices import bodies
SRC = '../../../../bank/pl22/pull_twice_mmwmmw.flyer'
L = int(sys.argv[1]); want = sys.argv[2] if len(sys.argv) > 2 else 'AB'
t0 = time.time()
f0 = Flyer.load(SRC); lab, comps = bodies(f0)
files = []
for c, b in sorted(lab.items(), key=lambda kv: (kv[1], kv[0])):
    if b not in want: continue
    f = Flyer.load(SRC); f.remove(c); f.push_limit = L
    fn = f'cf/{b}_{c[0]}_{c[1]}_{c[2]}.flyer'; f.save(fn); files.append(fn)
out = subprocess.run(['../../../../../target/release/loadhist', '1200', '120', str(L)] + files, capture_output=True, text=True, timeout=4.5).stdout
for l in out.split('\n')[1:]:
    if l: print(l[:100])
print('%.1fs' % (time.time() - t0))
