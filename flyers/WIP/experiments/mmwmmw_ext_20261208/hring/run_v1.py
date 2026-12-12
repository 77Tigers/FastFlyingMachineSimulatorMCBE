"""Export the helper-carried PL19 ring (v1_s3.pkl) as an extension: helpers prescribed, ring bodies natural."""
import sys, pickle, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
import spacetime
from spacetime_contract import export
d = pickle.load(open(HERE / 'v1_s3.pkl', 'rb'))
lim = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 15
ring = [n for n in d.bodies if n.startswith('X')]
helpers = {n: 8 for n in d.bodies if not n.startswith('X')}
res = export(d, HERE / f'out_v1_{lim}', inputs=helpers, outputs=ring, limit=lim,
             samples='--samples' in sys.argv, name='hring_v1')
for k, v in res.items(): print(k, v[0]); print(v[1])
