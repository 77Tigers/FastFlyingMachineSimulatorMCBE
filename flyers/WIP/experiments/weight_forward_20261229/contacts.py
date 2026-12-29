"""How many pushes could go through another piston (test builder of night-hints, CONTACT_SHOW): per flyer the heaviest segments: load, glue that is only hit and does nothing else, and [pushers that could go through a piston as it is placed, in some other role, all pushers]."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, '..', 'why_not_enough_20261229')); import compare
for n in compare.BANK['tune'].split() + compare.BANK['held'].split():
    o = subprocess.run([HERE + '/out/contact.exe', 'build', '--timing', compare.timing(n), '--from', compare.bank(n), '--steps', '10'], capture_output=True, text=True, env=dict(os.environ, GROUP_SHOW='1', CONTACT_SHOW='1')).stdout
    r = [json.loads(l) for l in o.splitlines() if l.startswith('{"thr')]; top = max(x['load'] for x in r); h = [x for x in r if x['load'] == top]
    print(f"{n:32} PL{top}: {len(h):2} heavy, {sum(x['alone'] > 0 for x in h):2} with a contact for nothing else; of these, a push could go through a piston there {sum(x['alone'] > 0 and x['through'][0] > 0 for x in h):2}, in another role {sum(x['alone'] > 0 and x['through'][1] > 0 for x in h):2}   {[x['through'] for x in h]}")
