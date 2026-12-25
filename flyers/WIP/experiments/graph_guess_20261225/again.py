"""`explore --same` once on every given flyer, all loads before and after in OUT.txt: again.py OUT EACH JOBS FLYER.. (a flyer that is in OUT.txt already is left out)"""
import sys, os, subprocess, random, bank, hunt
from concurrent.futures import ThreadPoolExecutor
out, each, jobs, files = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]; os.makedirs(out, exist_ok=True); over = lambda l: sum(max(0, x - 14) for x in l); old = open(out + '.txt').read() if os.path.exists(out + '.txt') else ''
def one(f):
    n = f"{out}/{os.path.basename(f)[:-6]}_{random.randrange(1000)}.flyer"; l = bank.graph(f)[2]; subprocess.run([hunt.exe, 'explore', f, each, str(random.randrange(10 ** 6)), n, *os.environ.get('HOW', '--same').split()], capture_output=True)
    m = bank.graph(n)[2] if os.path.exists(n) else l; s = f'{over(l)} > {over(m)} {l} > {m} {sum(m)} {f} {n if m != l else ""}'; print(s, flush=True); open(out + '.txt', 'a').write(s + '\n')
with ThreadPoolExecutor(jobs) as ex: list(ex.map(one, [f for f in dict.fromkeys(files) if f + ' ' not in old]))
