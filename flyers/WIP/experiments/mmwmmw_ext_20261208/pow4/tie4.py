"""2-fold tie for pow4 designs: front body F_<word><S|H> <-> F_<word><H|S>, ring X_i <-> X_i+3, (x,y,z) -> (x,5-y,2-z)."""
def tie(b, c):
    if b.startswith('F_'): nb_ = b[:-1] + ('H' if b[-1] == 'S' else 'S')
    else: nb_ = 'X' + str((int(b[1]) + 3) % 6)
    return nb_, (c[0], 5 - c[1], 2 - c[2])
