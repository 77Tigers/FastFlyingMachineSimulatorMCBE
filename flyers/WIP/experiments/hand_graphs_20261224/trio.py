"""Three segments that make m moves in 2m + 4 ticks, for every m from 4: trio.py M > a timing for `graph-construct build`.
A moves at 5, 7, .. 2m + 3; B at 1, 5, 7, .. 2m + 1; C at 1, 3, 9, 11, .. 2m + 3. Found by small.py at m = 7 and 8."""
import sys; sys.stdout.reconfigure(newline='\n')
m = int(sys.argv[1]); c = 2 * m + 4
for t in (range(5, c, 2), [1, *range(5, c - 2, 2)], [1, 3, *range(9, c, 2)]): print('word', ''.join('1' if i in t else '0' for i in range(c)))
for victim, how, by, count in ((2, 'push', 0, m - 1), (2, 'pull', 0, 1), (1, 'push', 2, m - 1), (1, 'push', 0, 1), (0, 'push', 2, m - 1), (0, 'pull', 1, 1)): print('arrow', victim, how, by, count)
