"""for each layout in a file, the material assignments with an error-free base: python matsweep.py FILE"""
import sys, os, json, itertools, importlib, time
T = time.time()
for line in open(sys.argv[1]):
    os.environ['C3LAY'] = line.strip(); good = []
    for ms in itertools.product('SH', repeat=6):
        if ms[0] != 'S': continue
        os.environ['C3MATS'] = json.dumps(dict(zip(['P', 'Q', 'R', 'W01', 'W23', 'W45'], ms)))
        import c3; importlib.reload(c3)
        try: d = c3.build([]).d
        except ValueError: continue
        if not c3.errs(d): good.append(''.join(ms))
    print(len(good), good[:6], line.strip()[:90])
    if time.time() - T > 4.5: break
