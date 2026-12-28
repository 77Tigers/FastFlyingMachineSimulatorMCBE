"""Per segment of a flyer: load, what it is made of, who moves it, how much it gives, how many partners: who.py FLYER"""
import collections, json, subprocess, sys; from paths import EXE
f = sys.argv[1]; w = json.loads(subprocess.run([EXE, 'world', f], capture_output=True, text=True).stdout); T = subprocess.run([EXE, 'timing', f], capture_output=True, text=True).stdout.splitlines()
made = collections.defaultdict(collections.Counter); [made[c[0]].update([c[1].split('(')[0]]) for c in w['cells']]; pist = {}
arrows = [(int(a[1]), a[2], int(a[3]), int(a[4])) for l in T if (a := l.split())[0] == 'arrow']; loads = eval(next(l for l in T if l.startswith('loads'))[6:])
for i in sorted(range(len(loads)), key=lambda i: -loads[i]):
    by = ' '.join(f'{"<" if k == "pull" else ">"}{s}:{n}' for v, k, s, n in arrows if v == i); to = ' '.join(f'{"<" if k == "pull" else ">"}{v}:{n}' for v, k, s, n in arrows if s == i)
    print(f'{i:2} load {loads[i]:2} glue {made[i]["Glue"]:2} power {made[i]["Redstone"]+made[i]["Observer"]:2} other {sum(made[i].values())-made[i]["Glue"]-made[i]["Redstone"]-made[i]["Observer"]} pistons {loads[i]-sum(made[i].values()):2} | moved by {by:24} | moves {to:30} partners {len({s for v,_,s,_ in arrows if v==i}|{v for v,_,s,_ in arrows if s==i})}')
