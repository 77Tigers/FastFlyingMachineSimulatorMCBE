"""The least load of hub, S and arm all alone, for one arrangement per reach in out/a1/log.jsonl (see NOTES.md, The arm)"""
import sys,json,time,os
import os; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),'../pl14_theory_20261225']
sys.argv[1:]=['out/a1','0','best/ten_segments_only_the_arm_at_17.flyer']
import share, view as V, screen
seen=set()
for r in sorted(share.R,key=share.bad):
    c=share.canon(r)
    if not c: continue
    for name,s,x in (('arm',c[2],c[5]),('S',c[1],c[4]),('hub',c[0],c[3])):
        if (name,round(x)) in seen or not os.path.exists(r['file']): continue
        seen.add((name,round(x))); w,W=V.world(r['file']); P=V.pistons(w,W); lo=None; t=time.time(); out=[]
        for L in range(8,16):
            nb=[]; st='INFEASIBLE'
            for b in screen.boxes(min(5,max(0,L-3-1-(3 if name=='arm' else 0)))):
                st,got,*_=V.solve(W,[s],P,seconds=12,workers=1,box=b,weigh=True,limit={s:L})
                nb.append(st)
                if got: break
            if got: lo=L; break
        print(name,'reach',x,'least load alone',lo,'proved below' if 'UNKNOWN' not in nb else 'some open',f'built {r["loads"][s]}',round(time.time()-t),flush=True)
