"""Carrier candidates: for each piston slot without a carrier, the body-frame glue cells that would carry it.
cands(d, names=None) -> {piston: {(body, cell0): [slots it would carry]}} (only slots where the body moves)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx

def cands(d, names=None, only_missing=True):
    P = d.instantiate()
    errs = d.check(P)
    miss = {}
    for e in errs:
        if e[0] == 'no_carrier': miss.setdefault(e[2], set()).add(e[1])
    out = {}
    for p in P:
        if names and p.name not in names: continue
        need = miss.get(p.name, set()) if only_missing else {t for t in range(6) if not p.frozen(t)}
        if not need: continue
        res = {}
        for b in d.bodies.values():
            for t in range(6):
                if p.frozen(t) or not b.word[t]: continue
                for q in nb(p.P[t]):
                    c0 = sx(q, -b.D[t])
                    res.setdefault((b.name, c0), set()).add(t)
        # keep cells covering at least one needed slot, and report which slots they would touch while moving
        out[p.name] = {k: sorted(v) for k, v in res.items() if v & need}
    return out, miss

def occupied_any(d, P=None):
    """every (slot, pos) occupied, for a quick free test"""
    P = P or d.instantiate()
    occ_t = []
    for t in range(6):
        occ, _ = d.state(P, t); occ_t.append(occ)
    return occ_t

def free_for(d, body, c0, occ_t):
    """is body-frame cell c0 free (or own) at every slot start?"""
    b = d.bodies[body]
    for t in range(6):
        o = occ_t[t].get(b.pos(c0, t))
        if o and o[1] != body: return False, (t, o[1])
    return True, None
