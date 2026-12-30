import re,subprocess,sys
import os; X=os.path.abspath('target/release/gc-tile3.exe')
def rows(f):
    s=subprocess.run([X,'pistons',f],capture_output=True,text=True).stdout
    P=[(m[1],int(m[2]),(int(m[3]),int(m[4])),int(m[5]),m[6]) for m in re.finditer(r'(push|pull) (\d+) at \((-?\d+), (-?\d+)\) x (-?\d+)\s*\n\s*fires ([^\n]*?) contact',s)]
    at={(p[2],p[3]):p for p in P}; best=[]
    for p in P:
        q=p; row=[p]
        while (q:=at.get((q[2],q[3]+1))) and q[1]==p[1]: row.append(q)
        if len(row)>len(best): best=row
    return len(P),best
if __name__=='__main__':
    for f in sys.argv[1:]: n,b=rows(f); print(f,n,'pistons; longest row',len(b),b)
