"""Publish the verified plate extensions into flyers/extension_bank (N4).  Rerun after rebuilding out_* dirs."""
import json, shutil, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[5]
BANK = ROOT / 'flyers/extension_bank'
HERE = pathlib.Path(__file__).resolve().parent

def rot(w, k): return w[k:] + w[:k]

ENTRIES = [
    dict(id='n4_15', src='out_unitA', cells=17, load=8,
         key_shift=1, carriers=['TA_in', 'TB_in'], targets=['P_out'], action='push@1',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_unitA.py --samples',
         notes='''# n4_15  Unit A: mmwmmw plate clamped by two towers (N4)   STATUS: PASS both orders, 80/80 each
Own design (not reference-derived), flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitA.py.
Plate P (class 0, word wmmwmm here; 7 cells: core column RB,G,G,G,RB + one contact on each side) is moved by two
rigid push-then-pull clamps: tower TA (mwwmmm, window 1,2) holds a pusher behind P's +y contact and a sticky 4
ahead in the same lane, both fired at slot 1 (push at 1, pull at 2); tower TB (mmmmww) does the same in lane -y at
slot 4.  P's two core RBs power all four pistons, each only in its fire slot (relative offsets 0,1,2,1,1,1).
P rests in the slot after each pull, so nothing races.  2-fold symmetric (rot180 about the core, +3 slots).
Ports: TA_in, TB_in prescribed (5-cell rods carrying the pistons, caps 8); P_out natural.
Endogenous loads: P 7-8 (plate cells + its contact pushes).  Needs one tower of each window parity: the even-window
engines (screw6, mixed_screw, hill_climb) cannot drive it (see the closure analysis in NOTES.md of the experiment).
'''),
    dict(id='n4_16', src='out_aq2', cells=48, load=23,
         key_shift=1, carriers=['T1_in', 'T4_in'], targets=['P_out', 'Q_out'], action='push@1',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_aq2.py --samples',
         notes='''# n4_16  Unit AQ': two mmwmmw plates from two towers (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/aq2.py (+ aq2_route.py, run_aq2.py).
P (class 0) = Unit A (n4_15).  Q (class 2, rests 2,5) sits on top of P and is moved only by hopper stickies:
QB2 / QA2 (fired 0 / 3, pull at 1 / 4, Q's own RBs) ride on P's two contacts - P is the only body that can carry a
fire-0 hopper in slot 5 - and Q5 / Q2 (fired 5 / 2, pull at 0 / 3) are powered by P's two observers (P pulses at
2,3,5,0) and carried by Q and P.  Asymmetric.  Glue routed by tools/spacetime_route.py (optimal for its box).
Ports: T1_in, T4_in prescribed (caps 12); P_out, Q_out natural.
Endogenous loads are high: P 19 cells (22-23 with riders), Q 18 (20-22).  It is a mechanism proof (second plate
without any rigid host), not a load record.
'''),
    dict(id='n4_17', src='out_aqa1', cells=52, load=15,
         key_shift=1, carriers=['T1_in', 'T4_in'], targets=['P_out', 'Q_out'], action='push@1',
         rebuild="D6MATS='{\"T4\": \"H\"}' D6ROD=line TCAP=14 python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_aq3.py d6pickaqa1 out_aqa1 --samples  (run inside plates/)",
         notes='''# n4_17  Unit AQ (symmetric): two mmwmmw plates from two towers, all loads <= 15 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates: d6s.py (D6MODE=aq builder), aq3.py (module scans),
d6joint2.py (joint carrier CP-SAT), d6seq.py (body-by-body routing), d6pickaqa1.py + d6pickaqa1_sol.json (the answer),
run_aq3.py (export).  Same job as n4_16 at max load 15 instead of 23.
P (class 0) = Unit A (n4_15): clamped by T1 (push 1 / pull 2) and T4 (push 4 / pull 5), powered by P's core RBs.
Q (class 2, rests 2,5) sits 3 above P and is moved by four hopper stickies in two symmetric pairs:
  A0s fire 0 (pull Q at 1) powered by Q's own RB  <->  A0s' fire 3 (pull Q at 4);
  A5s fire 5 (pull Q at 0) powered by an observer on P (P pulses 2,3,5,0)  <->  A5s' fire 2 (pull Q at 3).
2-fold symmetric: (slot + 3, x + 2, y -> -y) maps P and Q to themselves and swaps the towers; every cell and
piston has its image.  All four bodies were routed with that symmetry tied; hopper carriers are shared between
the plates and the towers (towers carry 2-4 riders), which is what balances the loads.
Ports: T1_in, T4_in prescribed (honey 5-cell rods + 5 glue each, caps 14); P_out (slime), Q_out (honey) natural.
Loads (checker): P 13 cells (15 with riders), Q 11 (13-14), towers 10 (12-14); sim whole max action 14 (before_natural) / 15 (after_natural); tower input loads 11-14.
'''),
]

def main():
    ix = json.loads((BANK / 'index.json').read_text())
    ids = {e['id'] for e in ix['entries']}
    for E in ENTRIES:
        src = HERE / E['src']; dst = BANK / 'n4' / E['id']
        dst.mkdir(parents=True, exist_ok=True)
        for f in ['candidate.flyer', 'drive.txt', 'before_natural.json', 'after_natural.json']:
            shutil.copy(src / f, dst / f)
        (dst / 'NOTES.md').write_text(E['notes'] + f'Rebuild: {E["rebuild"]}\n')
        c = json.loads((src / 'before_natural.json').read_text())
        ports = []
        k = E['key_shift']
        for p in c['ports']:
            q = dict(name=p['name'], role=p['role'], word=p['word'], at=p['at'])
            if p['role'] == 'input':
                caps = [int((src / 'drive.txt').read_text().split()[4]) if ch == 'm' else None for ch in p['word']]
                q['caps'] = caps
            ports.append(q)
        wd = {p['name']: p['word'] for p in c['ports']}
        key = 'N4|C:' + '/'.join(rot(wd[n], k) for n in E['carriers']) + '|S:mmwmmw|' + \
              E['action'].split('@')[0] + '@' + str((int(E['action'].split('@')[1]) - k) % 6) + '|T:' + \
              '+'.join(rot(wd[n], k) for n in E['targets'])
        ent = dict(id=E['id'], family='N4', period_ticks=12, advance=4, bps=3.333, key=key,
                   source_flyer=None, cells=E['cells'], recurrence='exact', boundary_envelope=None, ports=ports,
                   prescribed_strokes_per_period=8,
                   reference=dict(endogenous_max_load=E['load'],
                                  orders_80_samples=dict(before_natural=True, after_natural=True)),
                   best=dict(status='own design (mmwmmw extension work 2026-12-08)'),
                   path=f'flyers/extension_bank/n4/{E["id"]}', note='hand-built with tools/spacetime.py')
        ix['entries'] = [e for e in ix['entries'] if e['id'] != E['id']] + [ent]
        print(E['id'], key)
    open(BANK / 'index.json', 'w', newline='\n').write(json.dumps(ix, indent=2) + '\n')

if __name__ == '__main__': main()
