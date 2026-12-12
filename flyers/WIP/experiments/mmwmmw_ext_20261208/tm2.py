import pickle
from tmodel import *
import scan3_kit as K
delta = tuple(int(v) for v in sys.argv[1].split(',')); var = sys.argv[2]; oc = int(sys.argv[3])
pad = int(sys.argv[4]) if len(sys.argv) > 4 else 2
t = K.build_kit(delta, var, oc)
r = solve(t, delta, box_pad=pad, budget=float(sys.argv[5]) if len(sys.argv) > 5 else 3.0)
if r:
    sol, d = r
    print(sorted(sol.items())); d.report()
    pickle.dump((delta, var, oc, sol), open(f'tm_{sys.argv[1]}_{var}_{oc}.pkl', 'wb'))
