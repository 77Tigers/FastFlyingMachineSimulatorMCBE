"""Explores every flyer of a folder for some seconds: explore.py EXE FOLDER SECONDS [SEED] [ONLY,ONLY]. No segment may go. Prints the blocks above 14 before and after, against the price that join.py gave the place."""
import json, os, re, subprocess, sys
exe, folder, seconds = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]; seed = (sys.argv[4:] or ['1'])[0]; only = sys.argv[5].split(',') if sys.argv[5:] else None
for i, one in enumerate(json.load(open(os.path.join(folder, 'list.json')))):
    if only and str(i) not in only: continue
    out = one['file'].replace('.flyer', f'_{seconds}s{seed}.flyer')
    if os.path.exists(out): continue
    said = subprocess.run([exe, 'explore', one['file'], seconds, seed, out, '--keep'], capture_output=True, text=True).stdout; m = re.findall(r'loads \[(.*?)\]', said)
    if not m: print(i, 'nothing', said[-200:]); continue
    loads = [int(x) for x in m[-1].split(',')]; over = lambda l: sum(max(0, x - 14) for x in l)
    print(f"{i:2} price {one['price']:5.1f} ticks {one['ticks']} turn {one['turn']}{'m' if one['mirror'] else ' '}: {over(one['loads'])} -> {over(loads)} too many, all {sum(one['loads'])} -> {sum(loads)} | {sorted(loads, reverse=True)}", flush=True)
