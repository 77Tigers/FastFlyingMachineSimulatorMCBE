"""N2, mostly only pulled (question of the user): one chain without anything at the back: pulled.py LENGTH OUT.t
Each segment begins 2 ticks after the one behind it. It is pulled for its first move by the next one in front and for its last by the second one in front. So the back needs nobody: its last segments are pulled like all others, and give less. Only the front has nobody to pull it: the first is pushed twice by the third, the second once by the fourth."""
import sys
def text(n):
    words = ['word ' + ''.join('1' if (t - 2 * i) % 8 in (0, 2) else '0' for t in range(8)) for i in range(n)]
    return '\n'.join(words + [f'arrow {i} pull {i + 1} 1' for i in range(n - 1)] + [f'arrow {i} pull {i + 2} 1' for i in range(n - 2)] + [f'arrow {n - 1} push {n - 3} 2', f'arrow {n - 2} push {n - 4} 1']) + '\n'
if __name__ == '__main__': open(sys.argv[2], 'w').write(text(int(sys.argv[1])))
