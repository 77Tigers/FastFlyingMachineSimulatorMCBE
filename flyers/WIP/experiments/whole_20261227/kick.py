"""Many short tries from a flyer that is one or two segments away from the next PL: kick.py NAME.t FLYER STEPS HEAT SEEDS   A bit of heat everywhere, then cold. The report unstuck_20261227 says that 2 to 5 pistons are enough and that heat finds them. Prints loads of the best, writes out/kick_*.flyer."""
import json, os, subprocess, sys; from concurrent.futures import ThreadPoolExecutor; from grow import EXE
t, f, steps, heat, seeds = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); first = int(sys.argv[6]) if len(sys.argv) > 6 else 1; name = os.path.basename(f)[:-6]
def one(s):
    o = f'out/kick_{name[:24]}_{steps}_{heat}_{s}.flyer'; said = subprocess.run([EXE, 'lab', t, f, '--phases', f'{steps}:{heat}:0', '--growth', '1.6,1.6', '--shift', '20', '--seed', str(s), '-o', o], capture_output=True, text=True); r = json.loads(said.stdout) if said.stdout.startswith('{') else print(said.stderr[-200:]); return r and (r['best'], o)
with ThreadPoolExecutor(8) as p: got = sorted((r for r in p.map(one, range(first, first + seeds)) if r), key=lambda r: (max(r[0]), r[0].count(max(r[0]))))
for l, o in got[:5]: print(max(l), l.count(max(l)), l, o)
print('PLs', sorted(max(l) for l, _ in got))
