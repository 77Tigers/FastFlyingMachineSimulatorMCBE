"""2-fold tie for rdrive designs: H_<word><S|H> <-> H_<word><H|S>, X_i <-> X_i+3, (x,y,z) -> (x,5-y,2-z)."""
def tie(b, c):
    if b.startswith('H_'): nb_ = b[:-1] + ('H' if b[-1] == 'S' else 'S')
    elif b.startswith('X'): nb_ = 'X' + str((int(b[1]) + 3) % 6)
    else: nb_ = b
    return nb_, (c[0], 5 - c[1], 2 - c[2])
