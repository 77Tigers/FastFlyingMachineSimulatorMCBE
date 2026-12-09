"""Export the RB-less PL18 ring powered by 12 prescribed front bodies (fs1.pkl): front prescribed, ring natural."""
import sys, pickle, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
import spacetime
from spacetime_contract import export
d = pickle.load(open(HERE / 'fs1.pkl', 'rb'))
lim = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 18
ring = [n for n in d.bodies if n.startswith('X')]
helpers = {n: 4 for n in d.bodies if not n.startswith('X')}
res = export(d, HERE / f'out_fs1_{lim}', inputs=helpers, outputs=ring, limit=lim,
             samples='--samples' in sys.argv, name='front_power_fs1')
for k, v in res.items(): print(k, v[0]); print(v[1])
