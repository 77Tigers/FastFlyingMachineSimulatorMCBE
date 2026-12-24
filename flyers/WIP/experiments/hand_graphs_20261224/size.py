"""Blocks, PL and loads of flyers, the smallest first: size.py FLYER.. (counts the blocks in the file and those at the end of 1,000 ticks)"""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
from fastflyer import Flyer
exe = str(ROOT / 'target/release/fastflyer-research.exe'); out = []
for f in sys.argv[1:]:
    o = subprocess.run([exe, 'measure', f, '1000'], capture_output=True, text=True).stdout
    get = lambda k: int(re.search(k + r'=(\d+)', o)[1])
    out.append((len(Flyer.load(f).blocks()), get('end_blocks'), get('limit'), get('distance'), get('extension_failures'), Path(f).parent.name + '/' + Path(f).name))
print('blocks end PL distance failures'); [print(*x) for x in sorted(out)]
