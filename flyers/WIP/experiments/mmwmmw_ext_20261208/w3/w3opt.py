"""Routing driver for a w3 pick: several body orders, then rip-up passes (disconnected bodies first, then the
heaviest); keeps the best connected answer in PICK_sol.json.  Every step is its own `w3seq.py` run (< 5 s).
   python w3opt.py PICK [rounds]"""
import sys, subprocess, re, json, pickle, os, random
pick = sys.argv[1]; rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 4
B = ['P', 'Q', 'R', 'W01', 'W23', 'W45']
def run(*a):
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'w3seq.py'), pick, *a], capture_output=True, text=True, timeout=15)
    return r.stdout
def show():
    s = run('show')
    m = re.search(r"errors (\d+) .*?(\{.*\})", s); comps = eval(m.group(2))
    loads = {l.split()[0]: max(int(x) for x in re.findall(r'\d:(\d+)\(', l)) for l in s.splitlines() if l[:4].strip() in B}
    return int(m.group(1)), comps, loads
def best():
    return json.load(open(f'{pick}_best.json'))['load'] if os.path.exists(f'{pick}_best.json') else 999
def keep(tag):
    e, comps, loads = show(); mx = max(loads.values())
    ok = e == 0 and all(v == (1, 0) for v in comps.values())
    print(tag, 'errors', e, 'disconnected', [b for b, v in comps.items() if v != (1, 0)], 'loads', loads, flush=True)
    if ok and mx < best():
        st = pickle.load(open(f'{pick}_seq.pkl', 'rb'))
        json.dump({b: [list(c) for c in cs] for b, cs in st['added'].items()}, open(f'{pick}_sol.json', 'w'))
        json.dump({'load': mx}, open(f'{pick}_best.json', 'w')); print('  saved best', mx, flush=True)
    return ok, comps, loads
rnd = random.Random(1)
orders = [B, ['W01', 'W23', 'W45', 'P', 'Q', 'R'], ['Q', 'R', 'P', 'W45', 'W23', 'W01']]
for k in range(rounds):
    order = orders[k] if k < len(orders) else rnd.sample(B, 6)
    run('init')
    for b in order: run('gen', b, '1'); run('route', b, '4')
    ok, comps, loads = keep(f'order {" ".join(order)}')
    for p in range(2):
        for b in [b for b, v in comps.items() if v != (1, 0)]:
            run('rip', b, '2', '40')
        for b in sorted(loads, key=loads.get, reverse=True)[:3]:
            run('rip', b, '1'); run('rip', b, '2')
        ok, comps, loads = keep(f'  rip pass {p}')
