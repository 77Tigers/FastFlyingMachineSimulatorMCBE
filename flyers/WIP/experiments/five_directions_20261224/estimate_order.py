"""Does the estimate of the page put graphs in the right order? estimate_order.py FOLDER   A folder with NAME_SEED.t and NAME_SEED.flyer, from designs.py, loop_with_chains.py or shared_chain.py: estimated and built, per NAME, with the timing of the .t preferred."""
import sys, os, re, glob, json, subprocess, statistics as st, collections
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
found = collections.defaultdict(list)
for f in glob.glob(sys.argv[1] + '/*.flyer'): found[re.sub(r'_\d+\.flyer$', '', os.path.basename(f))].append(f)
def look(name):
    text = open(found[name][0][:-6] + '.t').read(); words = re.findall(r'^word (\d+)', text, re.M); arrows = re.findall(r'^arrow .*', text, re.M)
    said = subprocess.run([exe, 'estimate'], input='\n'.join([f"graph {len(words)} {words[0].count('1')} {len(words[0])}", *arrows, 'prefer ' + ' '.join(words)]) + '\n', capture_output=True, text=True); e = json.loads(said.stdout)
    loads = [list(map(int, re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout)[1].split(', '))) for f in found[name]]
    mean = lambda key: sum(p[key] for p in e['parts']) / len(words)
    return name, len(words), e['pl'], e['expected'], sum(e['loads']) / len(words), st.median(map(max, loads)), min(map(max, loads)), st.mean(sum(l) / len(l) for l in loads), mean('glue'), mean('pistons'), mean('redstone') + mean('power')
with ThreadPoolExecutor(3) as pool: rows = list(pool.map(look, found))
print(f"{'graph':24} segments | estimate PL, expected, mean | built PL middle, best, mean | estimate's glue, pistons, power")
for r in sorted(rows, key=lambda r: r[7]): print(f'{r[0]:24} {r[1]:3} | {r[2]:.0f} {r[3]:.1f} {r[4]:.1f} | {r[5]:.0f} {r[6]} {r[7]:.1f} | {r[8]:.1f} {r[9]:.1f} {r[10]:.1f}')
