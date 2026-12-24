"""The same as moves_table.py for every tick: what a mover that is so many ticks later can push or pull of a victim. ticks_table.py EXE VICTIM [MOVER]   words like 101010100000; ~ only with shoving"""
import re,subprocess,sys
exe,v=sys.argv[1:3]; x=sys.argv[3] if len(sys.argv)>3 else v
for t in range(len(x)):
    out={'push':{},'pull':{}}; w=x[-t:]+x[:-t] if t else x
    for l in subprocess.run([exe,'behaviours',v,w],capture_output=True,text=True).stdout.splitlines():
        m=re.match(r'0 +(\d+) (push|pull): fires.*moves',l)
        if m: out[m[2]].setdefault(int(m[1]),[]).append('shoves' in l)
    show=lambda d:' '.join(f"{s}{'~' if all(q) else ''}" for s,q in sorted(d.items()))
    if out['push'] or out['pull']: print(f"{t:3} later {w}: push {show(out['push']):14} pull {show(out['pull'])}")
