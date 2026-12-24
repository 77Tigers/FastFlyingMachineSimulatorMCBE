"""Reads 'NAME SEED: .. loads [..]' lines and shows the loads per copy: busy, back, pusher | chain. show.py SIZE"""
import re, sys
n = int(sys.argv[1])
for l in sys.stdin:
    m = re.search(r'^(.*?): PL (\d+), loads \[(.*?)\]', l)
    if m:
        L = list(map(int, m[3].split(','))); copies = [L[i:i + n] for i in range(0, len(L), n)]
        print(m[1], 'PL', m[2], ' ; '.join(' '.join(map(str, c[:3])) + ' | ' + ' '.join(map(str, c[3:])) for c in copies))
