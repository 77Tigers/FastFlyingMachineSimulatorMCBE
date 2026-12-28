"""What does the pull of the arm cost? The least load of the arm all alone (as floors.py), as it is, without its pull, and with the pull or the pistons that it brings elsewhere along x: armpull.py FLYER ARM"""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../pl14_theory_20261225')
import view as V, screen
def least(W, P, s, lo=8, hi=17):
    """(least load, is it a proof)"""
    sure = True
    for L in range(lo, hi):
        for b in screen.boxes(min(5, max(0, L - 3 - 1 - 3))):
            st, got, *_, lay = V.solve(W, [s], P, seconds=12, workers=1, box=b, weigh=True, limit={s: L})
            if got: return L, sure, lay
            sure &= st == 'INFEASIBLE'
    return None, sure, None
if __name__ == '__main__':
    f, s = sys.argv[1], int(sys.argv[2]); w, W = V.world(f); P = [p for p in V.pistons(w, W) if s in p[2]]; pull = lambda p: p[0].victim == s and p[0].sticky; bring = lambda p: p[0].victim != s
    print('as it is', least(W, P, s)[:2], flush=True); print('without pull', least(W, [p for p in P if not pull(p)], s)[:2], flush=True)
    for d in (-6, -4, -2, 2): print('pull', d, least(W, [(p[0], p[1] + d * pull(p), *p[2:]) for p in P], s, 10)[:2], flush=True)
    for d in (1, 2, 4): print('brings', d, 'nearer, without pull', least(W, [(p[0], p[1] + d * bring(p), *p[2:]) for p in P if not pull(p)], s)[:2], flush=True)
