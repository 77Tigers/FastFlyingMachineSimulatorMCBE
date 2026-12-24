"""What the blocks of some segments are for: jobs.py EXE TIMING FLYER SEGMENT..   Per block of glue: the pistons that need it."""
import re, subprocess, sys
exe, timing, flyer, *want = sys.argv[1:]
parts = subprocess.run([exe, 'parts', timing, flyer], capture_output=True, text=True).stdout
p = eval(parts)
for s in map(int, want): print(f'segment {s}: needed glue {p[s][0]}, other glue {p[s][1]}, power {p[s][2]}, pistons {p[s][3]}')
