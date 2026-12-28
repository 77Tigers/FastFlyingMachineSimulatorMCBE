"""6: what does a long chain of the builder look like beside the lightest one that is known (n3: 24 segments that push each other, PL8 is possible)?   crystal.py FLYER..
Per segment its load, and how its glue lies against that of the segment behind it, seen from where that one was when it did the same: the offset of the pistons between them."""
import sys; import lab; from lab import *
lab.EXE = EXE.replace('gc-lab.exe', 'gc-lab9.exe'); M = int(os.environ.get('MOVES', 3)); T = f'{OUT}/n{M}_24.t'; BACK = {3: 5, 4: 6}[M]
def shape(file):
    r = json.loads(subprocess.run([lab.EXE, 'lab', T, file, '--phases', '1:0:0'], capture_output=True, text=True).stdout); return r['begin'], r['shapes'][0]
def joints(sh, n):
    """Per segment how the pushers that move it are spread, up to turns: pistons relative to the first of them, and the step to the pushers of the next segment."""
    p = {}
    for v, share, k, victim, source, y, z, x in sh['pistons']: p.setdefault(victim, []).append((y, z, x))
    m = np.array(sh['middle']); return [tuple(np.round(m[i] - m[i - 1]).astype(int)) for i in range(BACK + 1, n)], [sorted(p[i]) for i in range(BACK, n)]
if __name__ == '__main__':
    for f in sys.argv[1:]:
        loads, sh = shape(f); own = [l - 20 for l in loads[BACK:]]; steps, pushers = joints(sh, len(loads)); print(os.path.basename(f), 'back', loads[:BACK], '\n  loads ', *(f'{l:3}' for l in own)); 
        for k, name in enumerate(('side y', 'side z', 'ahead')): print(f'  {name}', '   ', *(f'{s[k]:3}' for s in steps))
        print('  columns   ', *(f'{len(set(q[:2] for q in p)):3}' for p in pushers))
