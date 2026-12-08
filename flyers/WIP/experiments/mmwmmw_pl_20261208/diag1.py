import sys
from route import Router, cp_model
from tower1 import skeleton
for off in [['power'], ['carry'], ['connect'], ['drag'], ['dest']]:
    sk = skeleton(); sk['off'] = off
    try:
        r = Router(sk)
    except Exception as e:
        print(off, 'ERR', e); continue
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = float(sys.argv[1]); s.parameters.num_workers = 12
    st = s.Solve(r.m)
    print(off, s.StatusName(st), round(s.WallTime(),1), flush=True)
