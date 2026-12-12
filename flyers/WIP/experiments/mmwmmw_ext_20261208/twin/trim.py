"""Remove one B11 glue cell (and its O image) from the PL18 tail-plate flyer; report distance / max load."""
import sys, pickle, subprocess, time
sys.path.insert(0, '../../../../..'); sys.path.insert(0, '.')
from fastflyer import Flyer, Kind
from gen import Twin, S
c = pickle.load(open('sqt_20.pkl', 'rb'))[0]; T = Twin('B11')
glue = sorted(p for p in T.H0 if S[0][p] in (1, 2))
i0, i1, L = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
t0 = time.time()
for i in range(i0, min(i1, len(glue))):
    q = glue[i]
    f = Flyer.load('twin_tailplate_pl18.flyer')
    # file coords equal build coords (checked: plate matched with offset 0)
    for w in (q, T.ohost(q, 0, c['Y2'], c['Z2'])):
        assert f.get(w) is not None and f.get(w).kind in (Kind.SLIME, Kind.HONEY), (w, f.get(w))
        f.remove(w)
    f.push_limit = L; f.save(f'cf/trim_{i}.flyer')
    out = subprocess.run(['../../../../../target/release/loadhist', '300', '60', str(L), f'cf/trim_{i}.flyer'], capture_output=True, text=True, timeout=3).stdout.split('\n')[1]
    print(i, q, out[:60])
    if time.time() - t0 > 3.5: break
