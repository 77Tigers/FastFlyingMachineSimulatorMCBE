"""Sorted results of many.sh, lightest first by the sum of 1.6^load per copy. show2.py LOG SEGMENTS_PER_COPY [HOW_MANY]"""
import re,sys
n=int(sys.argv[2]); out=[]
for l in open(sys.argv[1]):
    L=list(map(int,re.search(r'\[(.*?)\]',l)[1].split(','))); out.append((max(L),sum(1.6**(x-14) for x in L)/len(L)*n,l.split(':')[0],[L[i:i+n] for i in range(0,len(L),n)]))
for pl,w,name,c in sorted(out)[:int(sys.argv[3]) if len(sys.argv)>3 else 99]: print(f"{name} PL {pl} {w:.2f}", *(c[:1] if all(x==c[0] for x in c) else c))
