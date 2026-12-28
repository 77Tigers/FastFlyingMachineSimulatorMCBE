"""Who powers the pistons of a tiling: power.py EXE TILES PIECE. Per piston that moves the first copy: the copies (y, z, x, lag, as in clump.py) whose redstone alone gives it power at the right time."""
import json, os, subprocess, sys, tempfile; import clump
def powers(exe, tile, piece, near=3):
    sites = clump.places(tile, near); here = (0, 0, 0, 0); found = []
    for p in tile['pistons']:
        u = (*p['by']['to'], p['by']['x'], p['by']['lag']); who = []
        for w in sites:
            some = list(dict.fromkeys([here, u, w])); f = os.path.join(tempfile.gettempdir(), f'power{os.getpid()}.txt'); open(f, 'w').write(clump.cut(tile, piece, some)); lane = p['at'][:2]
            said = subprocess.run([exe, 'arrange', '-', f, f + '.flyer', '40'], capture_output=True, text=True).stdout
            if f'at ({lane[0]}, {lane[1]}) x {p["at"][2]} has no power' not in said: who.append(w)
        found.append(who)
    return found
def which(exe, tile, piece):
    """Per piston: 'own', one place that powers it, or 'none' if it takes more than one."""
    return ['own' if (0, 0, 0, 0) in who else who[0] if who else 'none' for who in powers(exe, tile, piece)]
if __name__ == '__main__':
    tile = json.loads([l for l in open(sys.argv[2]) if l[0] == '{'][0])
    for p, who in zip(tile['pistons'], powers(os.path.abspath(sys.argv[1]), tile, sys.argv[3], 3)): print('pull' if p['pull'] else 'push', p['at'], 'by', (*p['by']['to'], p['by']['x'], p['by']['lag']), '| power from', who if len(who) < 9 else "its own segment")
