"""Build carry_library.html: carry graphs (tools/carry_graph.py) of hand-picked flyers + the flat-4 proposal.

    python flyers/WIP/experiments/bps_40_13_20261212/build_carry_library.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from carry_graph import carry

PICKS = [  # (file, PL, bps, short note)
    ('flyers/bank/pl12/ab_push_pull_2body.flyer', 12, 2.5, ''),
    ('flyers/bank/pl12/human_hopping_pistons_uneven.flyer', 12, 2.5, ''),
    ('flyers/bank/pl15/four_segment_ring.flyer', 15, 2.5, ''),
    ('flyers/bank/pl19/five_segment_ring_low.flyer', 19, 3.0, ''),
    ('flyers/WIP/experiments/hill_climb_3p333/round1/screw6_pl18.flyer', 18, 3.333, ''),
    ('flyers/bank/pl18/nk_lat_n4.flyer', 18, 3.333, ''),
    ('flyers/bank/pl19/push_pull_mmwmmw_tight12.flyer', 19, 3.333, ''),
    ('flyers/bank/pl15/mixed_screw_pl15.flyer', 15, 3.333, ''),
    ('flyers/bank/pl39/ring26_40_13_obs39.flyer', 39, 3.077, '40/13'),
]


def proposal():
    import math
    nodes, edges = [], []
    for i, b in enumerate('VWU'):  # start slots 0, 2, 4
        a = math.pi / 2 + 2 * math.pi * i / 3
        nodes.append(dict(id=b, cells=0, x=0, y=3 * math.sin(a), z=3 * math.cos(a), moves=4, push=4,
                          pull=0, pistons=4, riders=4))
    nodes.append(dict(id='R', cells=0, x=0, y=0, z=0, moves=4, push=0, pull=4, pistons=2, riders=0,
                      dashed=True))
    for c, o in [('W', 'V'), ('U', 'W'), ('V', 'U')]:
        edges.append(dict(src=c, dst=o, w=10, pistons=4, kind='push'))
    for b in 'VWU':
        edges.append(dict(src=b, dst=b, w=6, pistons=3, kind='push'))
    for c in 'WU':
        edges.append(dict(src=c, dst='R', w=4, pistons=1, kind='pull', dashed=True))
    return dict(file='flat-4 proposal (paper)', name='flat-4 proposal', pl=None, bps=3.333,
                period_slots=6, nodes=nodes, edges=edges,
                note='paper only; screw6 on 3 bodies; R optional (+1 rider on W, U)')


def main():
    lib = []
    for f, pl, bps, note in PICKS:
        g = carry(os.path.join(ROOT, f))
        g.update(name=os.path.basename(f)[:-6], pl=pl, bps=bps, note=note)
        lib.append(g)
    lib.insert(5, proposal())  # beside screw6: same graph
    tpl = open(os.path.join(HERE, 'carry_library.tpl.html'), encoding='utf-8').read()
    out = tpl.replace('/*DATA*/null', json.dumps(lib))
    open(os.path.join(HERE, 'carry_library.html'), 'w', encoding='utf-8').write(out)
    print('wrote carry_library.html', len(lib), 'graphs')


if __name__ == '__main__':
    main()
