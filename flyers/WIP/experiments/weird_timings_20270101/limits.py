"""The lowest PL of a repeating pattern (all segments equal) per rhythm, with the exact search `graph-construct tile --best`.

usage: python limits.py OUT.jsonl BLOCKS PL SECONDS JOBS WORD..    (words also from standard input, one per line)

One line per rhythm and number of blocks: the lightest tile that was found, and whether the search came to the end (then there is no lighter one with so many blocks).
What is known already is not done again, and a search starts one below the lightest tile known for that rhythm."""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.environ.get('EXE') or os.path.join(HERE, '../../../../target/release/graph-construct.exe')
out, blocks, pl, seconds, jobs = sys.argv[1], *map(int, sys.argv[2:6]); words = sys.argv[6:] or sys.stdin.read().split()
known = [json.loads(l) for l in open(out)] if os.path.exists(out) else []
for word in words:
    mine = [k for k in known if k['word'] == word]
    if any(k['blocks'] == blocks and (k['done'] and k['asked'] >= pl or k['seconds'] >= seconds) for k in mine): continue
    best = min([k['pl'] for k in mine if k['pl']], default=99); ask = min(pl, best - 1); began = time.time()
    p = subprocess.Popen([EXE, 'tile', word, '--blocks', str(blocks), '--pl', str(ask), '--best', '--jobs', str(jobs)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try: text, err = p.communicate(timeout=seconds)
    except subprocess.TimeoutExpired: p.kill(); text, err = p.communicate()
    tiles = [json.loads(l) for l in text.splitlines() if l.endswith('}')]
    r = dict(word=word, moves=word.count('1'), cycle=len(word), blocks=blocks, asked=ask, pl=tiles[-1]['pl'] if tiles else None, done='nothing at' in err, seconds=round(time.time() - began, 1), error=err.strip()[-200:] if p.returncode not in (0, 1) and 'kinds' not in err else '', tile=tiles[-1] if tiles else None)
    known.append(r); open(out, 'a').write(json.dumps(r) + '\n')
    print(f"{r['moves']}/{r['cycle']} {word} blocks {blocks}: PL {r['pl']} {'exact' if r['done'] else 'cut off'} (asked {ask}), {r['seconds']} s {r['error']}", flush=True)
