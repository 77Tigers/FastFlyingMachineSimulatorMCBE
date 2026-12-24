"""A hard question for exact_layout.py in parts: cases.py FLYER SEGMENT,SEGMENT.. --free 0,1 --near 2 --pl 14 [--time 30] [--parallel 14] [--seconds S] [--log FILE] [--out FLYER] [more options of exact_layout.py]
The pushers of a segment have to be somewhere. Part N is the one in which place N has one and the places before it have none, so all parts together are the whole question, and each is much easier. A part
without an answer in --time is split again, by the next pusher of the next SEGMENT in the list (over and over again). If nothing is left without an answer there is no such flyer within that room.
--log keeps the answers: the same command goes on where it stopped."""
import argparse, collections, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait
from pathlib import Path
def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('flyer'); add('segments'); add('--parallel', type=int, default=14); add('--time', type=float, default=30); add('--out'); add('--seconds', type=float, default=1e9); add('--log')
    a, more = arg.parse_known_args(); end = time.time() + a.seconds; segments = list(map(int, a.segments.split(','))); known = {}
    if a.log and os.path.exists(a.log): known = {tuple(k): v for k, v in map(json.loads, open(a.log))}
    log = open(a.log, 'a') if a.log else None
    def ask(case, seconds):
        out = ['--out', f'{Path(a.out).with_suffix("")}_{"_".join(map(str, case))}.flyer'] if a.out else []
        said = subprocess.run([sys.executable, str(Path(__file__).with_name('exact_layout.py')), a.flyer, '--case', *map(str, case), '--hard', '--time', str(seconds), '--jobs', '1', *out, *more], capture_output=True, text=True); said = said.stdout + said.stderr
        if 'no such case' in said: return case, int(re.search(r'there are (\d+)', said)[1])
        return case, next((w for w in ('INFEASIBLE', 'UNKNOWN', 'DONE') if w in said), 'BROKEN ' + said[-300:])
    count, deepest, busy, todo, left = collections.Counter(), 0, set(), [(segments[0], 10 ** 6)], []
    with ThreadPoolExecutor(a.parallel) as pool:
        while todo or busy:
            while todo and len(busy) < a.parallel and time.time() < end:
                case = todo.pop()
                if case in known: count[known[case]] += 1; (todo.append((*case, segments[len(case) // 2 % len(segments)], 10 ** 6)) if known[case] == 'UNKNOWN' else None); continue
                busy.add(pool.submit(ask, case, a.time))
            if not busy: break
            done, busy = wait(busy, return_when=FIRST_COMPLETED)
            for case, what in (one.result() for one in done):
                deepest = max(deepest, len(case) // 2)
                if isinstance(what, int): todo += [(*case[:-1], i) for i in reversed(range(what))]; continue
                count[what.split()[0]] += 1
                if log: log.write(json.dumps([case, what]) + '\n'); log.flush()
                if what == 'UNKNOWN': todo.append((*case, segments[len(case) // 2 % len(segments)], 10 ** 6))
                elif what == 'DONE': print('FOUND', case, a.out, flush=True); end = 0
                elif what != 'INFEASIBLE': print(case, what); left.append(case)
    print(dict(count), f'{deepest} deep;', f'{len(todo) + len(left)} parts not answered' if todo or left else 'all parts answered: ' + ('found' if count['DONE'] else 'there is none within that room'))
if __name__ == '__main__': main()
