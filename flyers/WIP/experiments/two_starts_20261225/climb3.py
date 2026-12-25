"""climb.py of five_directions on three cores and with this folder's builder: climb3.py EXE WORDS OUT SECONDS STEPS SEED KEEP FLYER..   WORDS: which kinds of segments a change may bring in, like A or AKG.
Goes on from OUT/best.json when it is there (the flyers given are then only the first start)."""
import sys, os, json, ctypes
here = os.path.dirname(os.path.abspath(__file__)); five = here + '/../five_directions_20261224'; sys.path.insert(0, five); exe, kinds = os.path.abspath(sys.argv[1]), sys.argv[2]; sys.argv = ['climb.py'] + sys.argv[3:]
k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(int(os.environ.get('MASK', '7'), 0)))
import paper as P
state = sys.argv[1] + '/best.json'
if os.path.exists(state): sys.argv[6:] = [f for _, f, *_ in json.load(open(state)) if os.path.exists(f)]
P.NAMES = {P.word(b, i): f'{b}{i}' for b in kinds for i in range(3 if b == 'G' else 6)}
text = open(five + '/climb.py').read(); assert 'ThreadPoolExecutor(13)' in text and "P.exe = root + '/target/release/graph-construct.exe'" in text
exec(compile(text.replace('ThreadPoolExecutor(13)', f"ThreadPoolExecutor({os.environ.get('JOBS', 3)})").replace("P.exe = root + '/target/release/graph-construct.exe'", f'P.exe = {exe!r}').replace("x not in P.NAMES for x in w", "len(x) != 12 for x in w").replace("P.NAMES[x] for x in w", "P.NAMES.get(x, x) for x in w").replace('__file__', repr(five + '/climb.py')), 'climb.py', 'exec'))
