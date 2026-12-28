"""How much the links of a graph pull it apart: (total, per segment), as `graph-construct estimate` says it (`strain` in tools/src/construct/estimate.rs). The first version was here, with 2.5 blocks between the middles of all partners; see ../strain_20261228/NOTES.md."""
import numpy as np
from thin import graphs, EXE
def strain(S, words, made):
    graph = S.graph((words, made)); said = graphs.estimate(EXE, graph)
    if not said: return float('inf'), np.full(len(words), np.inf)
    per = np.zeros(len(words)); ends = [line.split() for line in graphs.text(graph).splitlines() if line.startswith('arrow')]
    for end, q in zip(ends, said['strain']): per[int(end[1])] += q; per[int(end[3])] += q
    return sum(said['strain']), per
