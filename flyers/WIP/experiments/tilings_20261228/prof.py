import sys, cProfile, pstats, any as T
class F:
    def __init__(s, r): s.r = r
    def result(s): return s.r
class Pool:
    def __init__(s, n): pass
    def __enter__(s): return s
    def __exit__(s, *a): pass
    def submit(s, f, x): return F(f(x))
T.ProcessPoolExecutor = Pool; T.as_completed = lambda on: iter(list(on)); sys.argv = ['x', *sys.argv[1:]]; p = cProfile.Profile(); p.runcall(T.main); pstats.Stats(p).sort_stats('tottime').print_stats(14)
