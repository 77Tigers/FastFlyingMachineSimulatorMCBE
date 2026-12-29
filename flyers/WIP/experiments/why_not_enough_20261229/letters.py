"""The letters that the page gives to the segments of the PL14 flyer (0_twenty_one.jpg), by number in its timing file."""
import compare
PUSH = 'AB BC CF CD FH HJ JL LN NP PR DE EG GI IK KM MO OQ QS ST TU'.split()
to = {}
for l in open(compare.timing('pl14_twenty_one_segments_333')):
    p = l.split()
    if p[0] == 'arrow' and p[2] == 'push': to.setdefault(int(p[3]), []).append((int(p[1]), int(p[4])))
name = {0: 'A'}; todo = [0]
while todo:
    s = todo.pop(); new = sorted(p[1] for p in PUSH if p[0] == name[s])
    # The two forks: C pushes D twice and F three times.
    for v, m in to.get(s, []):
        if v not in name: name[v] = ('D' if m == 2 else 'F') if name[s] == 'C' else new[0]; todo.append(v)
if __name__ == '__main__':
    print(sorted(name.items())); print('never filled', sorted(name[s] for s in (0, 3, 4, 5, 6, 7, 9, 12)))
