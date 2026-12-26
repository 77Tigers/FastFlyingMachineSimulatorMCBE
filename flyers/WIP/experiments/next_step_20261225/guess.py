"""What the estimate says about the graphs of record.py, for the first build of a graph: guess.py EXE STEPS.jsonl TIMING..  Writes STEPS_guess.json: {graph: loads}."""
import json, os, subprocess, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "joined_engines_20261225"))
import screen as flyers
exe, out = os.path.abspath(sys.argv[1]), {}
for f in sys.argv[3:]:
    lines = (subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout if f.endswith('.flyer') else open(f).read()).splitlines(); words = [l.split()[1] for l in lines if l.startswith('word')]
    ask = [f"graph {len(words)} {words[0].count('1')} {len(words[0])}", *(' '.join(l.split()[:5]) for l in lines if l.startswith('arrow')), 'steps 100', 'prefer ' + ' '.join(words)]; said = subprocess.run([exe, 'estimate'], input='\n'.join(ask) + '\n', capture_output=True, text=True)
    try: out[os.path.basename(f).rsplit('.', 1)[0]] = json.loads(said.stdout)['loads']
    except json.JSONDecodeError: print(f, said.stderr[-200:])
json.dump(out, open(sys.argv[2][:-6] + '_guess.json', 'w')); print({k: max(v) for k, v in out.items()})
