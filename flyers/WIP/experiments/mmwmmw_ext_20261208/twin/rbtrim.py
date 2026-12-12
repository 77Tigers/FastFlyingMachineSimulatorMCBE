"""Remove B11 RB / cells (and O images) from the PL18 tail-plate flyer; loadhist at limit L.  python rbtrim.py L x,y,z ..."""
import sys, pickle, subprocess, time
sys.path.insert(0, '../../../../..'); sys.path.insert(0, '.')
from fastflyer import Flyer, Kind
from gen import Twin, S
c = pickle.load(open('sqt_20.pkl', 'rb'))[0]; T = Twin('B11')
L = int(sys.argv[1]); qs = [tuple(map(int, a.split(','))) for a in sys.argv[2:]]
f = Flyer.load('twin_tailplate_pl18.flyer')
for q in qs:
    for w in (q, T.ohost(q, 0, c['Y2'], c['Z2'])):
        print(w, f.get(w).kind if f.get(w) is not None else None); f.remove(w)
f.push_limit = L; f.save('cf/rbtrim.flyer')
print(subprocess.run(['../../../../../target/release/loadhist', '1200', '120', str(L), 'cf/rbtrim.flyer'], capture_output=True, text=True, timeout=4).stdout)
