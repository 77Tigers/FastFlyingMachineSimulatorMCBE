import sys;sys.path.insert(0,'flyers/WIP/experiments/five_directions_20261224')
import os,paper as P,itertools,pickle
P.exe=os.path.abspath('target/release/graph-construct.exe')
W=sorted(P.NAMES);from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(3) as p: O=dict(zip(itertools.product(W,W),p.map(lambda a:P.options(*a),itertools.product(W,W))))
pickle.dump((dict(P.NAMES),O),open('flyers/WIP/experiments/graph_guess_20261225/out/options.pkl','wb'))
inv={v:k for k,v in P.NAMES.items()}
print(P.NAMES)
for s in W:
  o=O[inv['A0'],s]
  if o: print('A0 by',P.NAMES[s]);[print('  ',x) for x in o]
print(sum(bool(o) for o in O.values()), max(len(o) for o in O.values()))
