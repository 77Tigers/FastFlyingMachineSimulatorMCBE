"""How the estimate thinks that segments move each other, next to how a built flyer does it: pistons.py EXE LOG GRAPH [SEED]"""
import sys,os,json,subprocess,re; sys.path.append('../../../../tools'); import graphs
X=os.path.abspath(sys.argv[1]); R=[json.loads(l) for l in open(sys.argv[2])]
r=next(r for r in R if r['graph'].startswith(sys.argv[3]) and (len(sys.argv)<5 or r['seed']==int(sys.argv[4]))); g=graphs.parse(r['text'])
t='\n'.join([f"graph {len(g[0])} {g[0][0].count('1')} {len(g[0][0])}", *[l for l in r['text'].splitlines() if l.startswith('arrow')], 'words ' + ' '.join(g[0])]) + '\n'
o=subprocess.run([X,'estimate','--why'],input=t,capture_output=True,text=True); print(o.stdout[:6000]); print(o.stderr[:3000])
