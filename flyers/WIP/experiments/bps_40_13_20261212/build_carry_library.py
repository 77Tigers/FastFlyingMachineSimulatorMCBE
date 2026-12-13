"""Build carry_library.html: carry graphs (tools/carry_graph.py) of hand-picked flyers and one N_k flyer per class.

    python flyers/WIP/experiments/bps_40_13_20261212/build_carry_library.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from carry_graph import carry

NK = 'flyers/WIP/experiments/nk_constructor_20261022/out/best/'
PICKS = [  # (section, file, PL, bps, note, (warm, window) ticks), most interesting first
    ('Hand-picked', 'flyers/bank/pl15/mixed_screw_pl15.flyer', 15, 3.333, '', None),
    ('', 'flyers/bank/pl12/human_tm_smol_3bps.flyer', 12, 3.0, '', None),
    ('', 'flyers/bank/pl14/mmwmw_two_pulls.flyer', 14, 3.0, '', None),
    ('', 'flyers/bank/pl7/tm_7pl_2.5bps.flyer', 7, 2.5, 'A also moves once as a passenger of B', None),
    ('', 'flyers/bank/pl39/ring26_40_13_obs39.flyer', 39, 3.077, '40/13', None),
    ('', 'flyers/bank/pl26/n6_screw_ring_3p75.flyer', 26, 3.75, '', None),
    ('', 'flyers/bank/pl18/twin_screw_mmwmmw_tailplate.flyer', 18, 3.333, '', (20, 60)),
    ('', 'flyers/bank/pl12/human_3bps_original.flyer', 12, 3.0, '', None),
    ('', 'flyers/bank/pl19/push_pull_mmwmmw_tight12.flyer', 19, 3.333, '', None),
    ('', 'flyers/bank/pl56/wmwmmm_screw6.flyer', 56, 3.333, 'W class', None),
    ('', 'flyers/bank/pl71/ab_push_pull_9body.flyer', 71, 3.333, 'each body is only pushed or only pulled', None),
    ('', 'flyers/bank/pl43/mv4_symmetric_easy_compact.flyer', 43, 3.333, 'mv4', (200, 400)),
    ('N_k constructor (one per class)', NK + 'n02_pl9_link.flyer', 9, 2.5, 'k=2 link', None),
    ('', 'flyers/bank/pl13/nk_link_n3.flyer', 13, 3.0, 'k=3 link', (20, 40)),
    ('', NK + 'n04_pl24_nu_chains.flyer', 24, 3.333, 'k=4 nu chains', (20, 60)),
    ('', 'flyers/bank/pl24/nk_square_n5.flyer', 24, 3.571, 'k=5 square', (20, 60)),
    ('', NK + 'n06_pl26_lat.flyer', 26, 3.75, 'k=6 lat', None),
    ('', NK + 'n10_pl42_latbig.flyer', 42, 4.167, 'k=10 latbig', (20, 60)),
    ('', NK + 'n14_pl57_terrace.flyer', 57, 4.375, 'k=14 terrace', None),
]


def main():
    lib = []
    for sec, f, pl, bps, note, win in PICKS:
        g = carry(os.path.join(ROOT, f), *(win or ()))
        g.update(name=os.path.basename(f)[:-6], pl=pl, bps=bps, note=note, section=sec)
        print(g['name'], len(g['nodes']), max(n['max_load'] for n in g['nodes']), g['unowned_pistons'])
        lib.append(g)
    tpl = open(os.path.join(HERE, 'carry_library.tpl.html'), encoding='utf-8').read()
    out = tpl.replace('/*DATA*/null', json.dumps(lib))
    open(os.path.join(HERE, 'carry_library.html'), 'w', encoding='utf-8').write(out)
    print('wrote carry_library.html', len(lib), 'graphs')


if __name__ == '__main__':
    main()
