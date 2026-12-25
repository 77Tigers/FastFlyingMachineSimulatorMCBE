# noise: rebuild random logged graphs with other seed
import json,random,subprocess,re,time,numpy as np
R=[json.loads(l) for l in open('flyers/WIP/experiments/five_directions_20261224/out/graphs_5000_steps.jsonl') if l.strip()]
random.seed(5); m=lambda l:sum(l)/len(l); o=lambda l:sum(max(0,x-14) for x in l)/len(l)
a=[];end=time.time()+80;t0=time.time();k=0;fail=0
low=[r for r in R if m(r['loads'])<19]
while time.time()<end:
  r=random.choice(R if k%2 else low);k+=1
  t='\n'.join(['word '+w for w in r['words']]+['arrow %d %s %d %d'%tuple(x) for x in r['arrows']])+'\n'
  s=subprocess.run([__import__('os').path.abspath('target/release/graph-construct.exe'),'build','--steps','5000','--seed','7','-o','flyers/WIP/experiments/graph_guess_20261225/out/noise.flyer'],input=t,capture_output=True,text=True).stdout
  q=re.search(r'loads \[(.*?)\]',s)
  if not q: fail+=1;continue
  l=list(map(int,q[1].split(',')));a.append((k%2,m(r['loads']),m(l),o(r['loads']),o(l)))
a=np.array(a);print(len(a),'fail',fail,'s each',(time.time()-t0)/k)
for h in (0,1):
  b=a[a[:,0]==h];print(h,len(b),'corr',np.corrcoef(b[:,1],b[:,2])[0,1],'diff mean/std',(b[:,2]-b[:,1]).mean(),(b[:,2]-b[:,1]).std(),'std',b[:,1].std())
