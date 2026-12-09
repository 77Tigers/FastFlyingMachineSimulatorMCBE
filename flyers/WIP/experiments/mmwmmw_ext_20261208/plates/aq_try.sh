#!/bin/bash
# usage: aq_try.sh PICK "MODS-literal" [PCAP]  (env D6MODE=aq, D6BW, D6DZ)
p=$1; echo "MODS = $2" > $p.py; rm -f ${p}_seq.pkl
python d6seq.py $p init > /dev/null || exit 1
for b in P Q; do timeout 20 python d6seq.py $p gen $b 2 > /dev/null; timeout 20 python d6seq.py $p route $b 4 ${3:+$3} > /dev/null 2>&1; done
timeout 20 python d6seq.py $p gen T1 2 > /dev/null; timeout 20 python d6seq.py $p gen T4 2 > /dev/null
timeout 20 python d6seq.py $p route T1 4 ${4:+$4} > /dev/null 2>&1
python d6seq.py $p show | tail -1
python - $p <<'PY'
import os, sys, pickle, importlib
from d6s import *
p = sys.argv[1]; mods = importlib.import_module(p).MODS; st = pickle.load(open(f'{p}_seq.pkl', 'rb'))
A = build(mods); d = A.d
for b, cs in st['added'].items():
    for c in cs: d.bodies[b].cells[c] = ('G',)
e = d.check(); import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf): d.report()
print(p, 'errors', len(e), buf.getvalue().replace('\n', ' | '))
PY
