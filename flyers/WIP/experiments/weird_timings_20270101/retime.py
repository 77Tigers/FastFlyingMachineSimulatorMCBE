"""The graph of a flyer at another speed with as many moves: who makes how many moves of whom stays, the times are chosen anew. Says what the estimate thinks of it. usage: python retime.py EXE CYCLE OUT.jsonl FLYER|LOG.jsonl.."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools'))
import graphs, next_step
exe, cycle, out = os.path.abspath(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; some = {}
for a in sys.argv[4:]:
    if a.endswith('.flyer'): g, loads = graphs.look(exe, a); some[graphs.text(g)] = (float(next_step.level(loads)), os.path.basename(a))
    else:
        for r in graphs.rows_of(a):
            if r.get('loads') and r.get('text') and not r.get('up'): some[r['text']] = min(some.get(r['text'], (99, '')), (float(next_step.level(r['loads'])), os.path.basename(os.path.dirname(a))))
p = subprocess.Popen([exe, 'estimate', '--many'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1); found = []
def ask(words, arrows, c):
    p.stdin.write('\n'.join([f"graph {len(words)} {words[0].count('1')} {c}", *arrows, 'end']) + '\n'); p.stdin.flush(); return json.loads(p.stdout.readline() or 'null')
for text, (level, name) in sorted(some.items(), key=lambda a: a[1])[:int(os.environ.get('MOST', 300))]:
    words, _ = graphs.parse(text); arrows = [l for l in text.splitlines() if l.startswith(('arrow', 'dot'))]; old = ask(words, arrows, len(words[0])); new = ask(words, arrows, cycle)
    if not new or not isinstance(new['timing'], dict) or 'text' not in new['timing']: found.append((99, name, level, len(words), str(new and new['timing'])[:80], '')); continue
    found.append((new['burden'], name, level, len(words), old and old['burden'], new['timing']['text']))
found.sort(key=lambda f: (f[0], f[1]))
with open(out, 'w') as f:
    for b, name, level, n, old, text in found: f.write(json.dumps(dict(burden=b, name=name, level=level, size=n, old=old, text=text)) + '\n')
print(len(found), 'graphs,', sum(f[0] < 99 for f in found), 'with a timing')
for f in found[:25]: print(*f[:5])
print('\n'.join(str(f[:5]) for f in found if f[0] == 99)[:600])
