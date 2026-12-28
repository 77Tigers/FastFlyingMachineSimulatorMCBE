"""The lowest PL for every mixture of pushes and pulls: map.py STEPS MINUTES PARALLEL [SPEEDS] [EXTRA for any.py]: from the lowest PL that is thinkable upwards, so many minutes for each (all places if that is done sooner), until one is found. -> out/map.txt, out/found.jsonl"""
import os, re, subprocess, sys; HERE = os.path.dirname(os.path.abspath(__file__)); steps, minutes, par = sys.argv[1:4]; speeds = (sys.argv[4] if len(sys.argv) > 4 else '2,3,4').split(','); extra = sys.argv[5:]
for m in map(int, speeds):
    for pulls in range(m + 1):
        for pl in range(2 * m + 1, 40):
            said = subprocess.run([sys.executable, 'any.py', str(m), str(2 * m + 4), str(pulls), '--steps', steps, '--pl', str(pl), '--minutes', minutes, '--parallel', par, '--out', 'out/found.jsonl', *(['--all'] if steps == '1' else []), *extra], capture_output=True, text=True, cwd=HERE); line = (said.stdout.strip().splitlines() or [said.stderr[-300:]])[-1]
            print(f'PL{pl}? ' + line[:330], flush=True)
            if 'lightest PLNone' not in line: break
