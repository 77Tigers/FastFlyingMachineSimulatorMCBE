"""What the segments of the loop are made of: loopparts.py FLYER..   For hub, S and arm: load = needed glue + connecting glue + power + pistons, and the reach"""
import sys, subprocess, json, bank, profiles, hunt
files = sys.argv[1:]; sys.argv[1:] = ['out/lp', '0', files[0]]; import share
if __name__ == '__main__':
    for f in files:
        l, e = profiles.profile(f); w, a, _ = bank.graph(f); c = share.canon(dict(reach=[[*x, y] for x, y in e.items()], w=w, a=a)); open('out/lp.t', 'w').write(hunt.text(w, a)); p = json.loads(subprocess.run([hunt.exe, 'parts', 'out/lp.t', f], capture_output=True, text=True).stdout)[0:]
        p = p[0] if isinstance(p[0][0], list) else p; twin = next(v for v, k, s, _ in a if s == c[0] and v != c[1]); print(sum(max(0, x - 14) for x in l), sum(l), ' | '.join(f"{n} {l[i]} = {'+'.join(map(str, p[i]))}" + (f' reach {r:g}' if r is not None else '') for n, i, r in zip(('hub', 'S', 'arm', 'twin'), (*c[:3], twin), (*c[3:], None))), f.split('/')[-1])
