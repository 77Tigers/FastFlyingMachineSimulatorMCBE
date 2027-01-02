"""One built flyer next to its estimate, segment by segment: look.py EXE FLYER.."""
import sys,os,subprocess,json
sys.path.append('../../../../tools'); import graphs,next_step
exe=os.path.abspath(sys.argv[1])
for f in sys.argv[2:]:
    g,loads=graphs.look(exe,f); s=graphs.estimate(exe,g); n=len(loads); torn=[0]*n
    for l,v in zip([l.split() for l in graphs.text(g).splitlines() if l.startswith('arrow')],s['strain']): torn[int(l[1])]+=v; torn[int(l[3])]+=v
    print(f,'level',round(next_step.level(loads),2),'expected',s['expected'])
    for i in range(n):
        p=s['parts'][i]; print(f"{i:2} {g[0][i]} built {loads[i]:2} said {s['loads'][i]:4} diff {loads[i]-s['loads'][i]:+5.1f}  glue {p['glue']} red {p['redstone']} pist {p['pistons']} power {p['power']} long {s['extra'][i]} strain {torn[i]:.0f} |", ', '.join(f"{k[1]} by {k[2]} x{v}" for k,v in sorted(g[1].items()) if k[0]==i))
