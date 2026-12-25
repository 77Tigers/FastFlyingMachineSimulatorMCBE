"""The least load of a segment alone when all pistons that it brings are D blocks nearer (D > 0) or further: shifted.py FLYER SEGMENT D..   So the reach is shared evenly, all pistons in the planes in which they stand now"""
import sys, armpull as A, view as V
f, s = sys.argv[1], int(sys.argv[2]); w, W = V.world(f); P = [p for p in V.pistons(w, W) if s in p[2]]
for d in map(int, sys.argv[3:]): print(f'segment {s}, what it brings {d} nearer:', *A.least(W, [(p[0], p[1] + d * (p[0].victim != s), *p[2:]) for p in P], s, 7)[:2], flush=True)
