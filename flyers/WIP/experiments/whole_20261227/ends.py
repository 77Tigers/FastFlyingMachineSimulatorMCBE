import subprocess,re,sys,collections
for f in sys.argv[1:]:
    t=subprocess.run(['../../../../target/release/graph-construct.exe','timing',f],capture_output=True,text=True); t=t.stdout+t.stderr
    loads=eval(re.search(r'loads (\[.*?\])',t)[1]); words=re.findall(r'^word (\S+)',t,re.M); n=len(words); dots=re.findall(r'^dot (.*)$',t,re.M)
    out=collections.defaultdict(list); inn=collections.defaultdict(list)
    for v,w,s,k in re.findall(r'^arrow (\d+) (\w+) (\d+) (\d+)',t,re.M):
        src=[int(s)] if int(s)<n else list(map(int,dots[int(s)-n].split()))
        for q in src: out[q].append((w,int(v),int(k)))
        inn[int(v)].append((w,src if len(src)>1 else src[0],int(k)))
    print(f.split('/')[-1],n,'segments',max(loads))
    for i in range(n): print('  ',i,words[i],'load',loads[i],'moved by',' '.join(f"{w}{s}x{k}" for w,s,k in inn[i]),'| moves',' '.join(f"{w}{v}x{k}" for w,v,k in out[i]))
