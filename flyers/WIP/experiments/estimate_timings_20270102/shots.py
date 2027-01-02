"""How do the pistons of built flyers fire? shots.py EXE LOG..: per timing how many pistons fire once, twice, .. per cycle, stay out longer than needed, are carried by a third segment, and how long ahead of its move each fires."""
import collections, os, re, subprocess, sys
import judge
exe = os.path.abspath(sys.argv[1]); C = collections.defaultdict(collections.Counter); N = collections.Counter()
for f in sys.argv[2:]:
    for r, y in judge.read([f]):
        if N[r['name']] >= 12: continue
        N[r['name']] += 1
        for line in subprocess.run([exe, 'pistons', f'{os.path.dirname(f)}/flyers/{r["seed"]}.flyer'], capture_output=True, text=True).stdout.splitlines():
            if re.match('(pull|push) ', line): kind = line[:4]; roles = 0; C[r['name']][kind] += 1
            elif line.startswith('   fires'):
                roles += 1; shots = line.split('contact')[0].split('fires')[1].strip(); C[r['name']][f'{kind} {"role2 " if roles == 2 else ""}{shots.count("for") or shots}'] += 0
                C[r['name']]['shots: ' + str(len(re.findall(r'\d+', shots)))] += 1
for n in C: print(n, N[n], dict(C[n].most_common(12)))
