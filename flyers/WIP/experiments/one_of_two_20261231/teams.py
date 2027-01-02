"""Short lines about what `graph-construct team` finds: teams.py WORD.. -- the same options. Only the least around it for each set of moves and traits."""
import sys, subprocess, json, os
from pathlib import Path
EXE = str(Path(__file__).resolve().parents[4] / 'target/release/gc-team.exe')
def ask(args, timeout=60):
    try: r = subprocess.run([EXE, 'team', *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired: return None
    return [json.loads(line) for line in r.stdout.splitlines()]
def yes(one): return [a for a in one['answers'] if a[-1] is not None]
def brief(one):
    a = yes(one); made = one['made']; border = [x[-1] for x in a if x[0] == 'border']; over = [f'{x[1]}@{x[2]}' for x in a if x[0] == 'over']
    return f"w{one['weight']} makes {made} races {one['races']} spare {one['spare']} states {one['states']}/{one['all']} over {over} border {border}: " + ' '.join(f'{x[0]}{x[2]}{x[3]:+d}' for x in a if x[0] in ('carry', 'pulse', 'still'))
if __name__ == '__main__':
    found = ask(sys.argv[1:], 160)
    if found is None: raise SystemExit('too slow')
    best = {}
    for one in found: best.setdefault((str(one['made']), str(one['races']), one['spare'], one['states'] > 1), one)
    print(len(found), 'ways'); [print('  ', brief(one)) for one in best.values()]
