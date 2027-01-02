import sys; sys.argv=['look.py','out/effort_d.pkl']
from look import *
b=lambda x:x['load']+.5*x['power']-x['red']+.5*x['torn']
rng=np.random.default_rng(1)
def both(name,w):
    f=lambda x:add(w(x)); a,c=link(f,'short'),link(f,'long'); print(f'{name:30}','  '.join(f'{k} {a.get(k,(0,0))[0]:+.2f} {c[k][0]:+.2f}' for k in ('4/12','3/10','5/14','4/13')))
print('graphs with long builds:',{k:len(v) for k,v in S.items()},'; per speed: link with short builds, with long builds')
both('now',b)
for a in (.5,1): both(f'way to power -{a}',lambda x:b(x)-a*x['far'])
for a in (.5,1,1.5): both(f'and power for others -{a}',lambda x:b(x)-x['far']-a*x['power'])
for a in (.5,1,1.5): both(f'only power for others -{a}',lambda x:b(x)-a*x['power'])
for a in (.25,.5): both(f'strain -{a}',lambda x:b(x)-a*x['torn'])
print('the 4/13 graphs: size, now, without way and half of power, short middle, long lightest')
g=sorted(S['4/13'],key=lambda g:level(g['long'],True))
for q in g: x=q['said']; print(len(x['load']),round(add(b(x))-2.2,2),round(add(b(x)-x['far']-.5*x['power'])-2.2,2),round(level(q['short'],False),2) if q['short'] else None,len(q['short']),round(level(q['long'],True),2),max(s for s,_ in q['long']))
