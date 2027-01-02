"""Who carries the pistons that push segment 1 in a back of last.py? usage: python who.py TIMING SEED STEPS"""
import os, re, subprocess, sys, collections
EXE = os.path.abspath(os.environ.get('EXE') or '../../../../target/release/graph-construct.exe'); out = sys.argv[1] + '.txt'
said = subprocess.run([EXE, 'build', '--timing', sys.argv[1], '--steps', sys.argv[3], '--builders', '1', '--seed', sys.argv[2], '-o', out], capture_output=True, text=True).stdout; print(said.splitlines()[0][:140])
text = subprocess.run([EXE, 'pistons', out], capture_output=True, text=True).stdout
for m in re.finditer(r'^(push|pull) ([01]) at .*\n((?:   fires .*\n)+)', text, re.M):
    for l in m[3].splitlines():
        rides = collections.Counter(s for c in re.findall(r'\[([\d, ]*)\]', l.split('carry')[1]) for s in c.replace(' ', '').split(',') if s)
        print(f"{m[1]} {m[2]}: {l.split(' contact')[0].strip()}, moves with segment:", dict(rides.most_common()))
