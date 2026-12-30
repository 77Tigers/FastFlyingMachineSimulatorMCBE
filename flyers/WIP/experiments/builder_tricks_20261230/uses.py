"""Which long builds use something that the builder of before the tricks does not know? python uses.py OLD_EXE FLYER.. (that builder says what it would have to build anew)."""
import re, subprocess, sys
said = subprocess.run([sys.argv[1], 'read', *sys.argv[2:]], capture_output=True, text=True).stdout
new = [int(n) for n in re.findall(r'^PART .*: (\d+) pistons', said, re.M)]
print(f'{len(new)} of {len(sys.argv) - 2} flyers, pistons that it does not know in each:', *sorted(new, reverse=True))
