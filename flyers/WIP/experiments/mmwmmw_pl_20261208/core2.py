import sys, layouts
from route2 import Router2
from ortools.sat.python import cp_model
spec = getattr(layouts, sys.argv[1])(); spec['off'] = sys.argv[2].split('+') if len(sys.argv) > 2 and sys.argv[2] else []
r = Router2(spec)
m = r.m
m.AddAssumptions(list(r.tags.values()))
s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = 600; s.parameters.num_workers = 1
st = s.Solve(m)
print(s.StatusName(st))
inv = {v.Index(): k for k, v in r.tags.items()}
for i in s.SufficientAssumptionsForInfeasibility(): print(inv.get(i, i))
