import subprocess,os,sys,itertools
X=os.path.abspath('target/release/gc-tile3.exe'); O=32768
def row(sticky=(0,0,0)):
    w=[''.join('1' if (t-2*l)%10 in(0,2,4) else '0' for t in range(10)) for l in range(5)]
    for c in itertools.combinations(range(5),3):
        x=''.join('1' if t%2==0 and t//2 in c else '0' for t in range(10))
        if x not in w: w.append(x)
    return w
def text(cells,extra=''):
    w=row(); T=[f'word {x} slime' for x in w]; T[2]=T[2].replace('slime','honey')
    c=[(0,'Glue',0,0,3)]+[(2,'Glue',1,0,k) for k in range(3)]+cells
    T+=[f'cell {s} {k} {O+y} {O+z} {O+x}' for s,k,y,z,x in c]
    car=lambda own,b: ' '.join(','.join(map(str,v)) if (v:=(own.get(t,[])+b.get(t,[]))) else '-' for t in range(10))
    for q,(shot,moves,x) in enumerate([(0,(4,6,8),0),(2,(0,6,8),1),(4,(0,2,8),2)]):
        by={t:[2] for t in moves if t in(4,6,8)}
        T+=[f'piston 0 0 1 {10+q} {O} {O} {O+x}',f"role {shot}:0 0 {','.join(map(str,moves))} - - {car({},by)}"]
    return '\n'.join(T)+'\n'
def check(cells,name='h'):
    f=f'out/three_in_a_row/{name}.txt'; open(f,'w',newline='\n').write(text(cells)); return subprocess.run([X,'check',f],capture_output=True,text=True)
if __name__=='__main__':
    r=check([]); print(r.stdout,r.stderr[-300:])
