"""prof.py EXE args...: samples all threads, prints exclusive per line/function & inclusive per function"""
import ctypes, sys, subprocess, time, collections
from ctypes import wintypes as W
k=ctypes.WinDLL('kernel32',use_last_error=True); d=ctypes.WinDLL('dbghelp',use_last_error=True)
class TE(ctypes.Structure): _fields_=[('s',W.DWORD),('u',W.DWORD),('tid',W.DWORD),('pid',W.DWORD),('a',W.LONG),('b',W.LONG),('f',W.DWORD)]
class Addr(ctypes.Structure): _fields_=[('Offset',ctypes.c_uint64),('Segment',W.WORD),('Mode',W.DWORD)]
class SF(ctypes.Structure): _fields_=[('pc',Addr),('ret',Addr),('frame',Addr),('stack',Addr),('bstore',Addr),('ft',ctypes.c_void_p),('params',ctypes.c_uint64*4),('Far',W.BOOL),('Virtual',W.BOOL),('Reserved',ctypes.c_uint64*3),('KdHelp',ctypes.c_uint64*20)]
class SI(ctypes.Structure): _fields_=[('SizeOfStruct',W.ULONG),('TypeIndex',W.ULONG),('Reserved',ctypes.c_uint64*2),('Index',W.ULONG),('Size',W.ULONG),('ModBase',ctypes.c_uint64),('Flags',W.ULONG),('Value',ctypes.c_uint64),('Address',ctypes.c_uint64),('Register',W.ULONG),('Scope',W.ULONG),('Tag',W.ULONG),('NameLen',W.ULONG),('MaxNameLen',W.ULONG),('Name',ctypes.c_char*500)]
class LN(ctypes.Structure): _fields_=[('SizeOfStruct',W.DWORD),('Key',ctypes.c_void_p),('LineNumber',W.DWORD),('FileName',ctypes.c_char_p),('Address',ctypes.c_uint64)]
H=W.HANDLE
k.OpenThread.restype=H; k.CreateToolhelp32Snapshot.restype=H
for f in (k.SuspendThread,k.ResumeThread,k.CloseHandle): f.argtypes=[H]
k.GetThreadContext.argtypes=[H,ctypes.c_void_p]
k.Thread32First.argtypes=k.Thread32Next.argtypes=[H,ctypes.c_void_p]
d.SymInitialize.argtypes=[H,ctypes.c_char_p,W.BOOL]; d.SymRefreshModuleList.argtypes=[H]
d.SymFromAddr.argtypes=[H,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p]
d.SymGetLineFromAddr64.argtypes=[H,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p]
d.StackWalk64.argtypes=[W.DWORD,H,H,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p]
fta=ctypes.cast(d.SymFunctionTableAccess64,ctypes.c_void_p); gmb=ctypes.cast(d.SymGetModuleBase64,ctypes.c_void_p)
p=subprocess.Popen(sys.argv[1:],stdout=subprocess.DEVNULL); h=H(int(p._handle))
time.sleep(.15); d.SymSetOptions(0x10|0x2|0x4); d.SymInitialize(h,None,True)
raw=ctypes.create_string_buffer(1232+16); base=ctypes.addressof(raw); base+=(-base)%16
u64=lambda o:ctypes.cast(base+o,ctypes.POINTER(ctypes.c_uint64))
stacks=collections.Counter(); hs={}; wait=0
def threads():
    s=k.CreateToolhelp32Snapshot(4,0); t=TE(); t.s=ctypes.sizeof(t); o=k.Thread32First(s,ctypes.byref(t))
    while o:
        if t.pid==p.pid and t.tid not in hs: hs[t.tid]=H(k.OpenThread(0x1FFFFF,False,t.tid))
        o=k.Thread32Next(s,ctypes.byref(t))
    k.CloseHandle(s)
ps=ctypes.WinDLL('psapi'); mods=(ctypes.c_void_p*200)(); need=W.DWORD(); ps.EnumProcessModules.argtypes=[H,ctypes.c_void_p,W.DWORD,ctypes.c_void_p]
ps.EnumProcessModules(h,mods,ctypes.sizeof(mods),ctypes.byref(need)); EXEBASE=mods[0]
ps.GetModuleBaseNameA.argtypes=[H,ctypes.c_void_p,ctypes.c_char_p,W.DWORD]
MODS=[]
for m in mods[:need.value//8]:
    b=ctypes.create_string_buffer(100); ps.GetModuleBaseNameA(h,m,b,100); MODS.append((m,b.value.decode()))
MODS.sort()
n=0
while p.poll() is None:
    if n%50==0: threads(); d.SymRefreshModuleList(h)
    n+=1
    for tid,th in list(hs.items()):
        if k.SuspendThread(th)==0xFFFFFFFF: hs.pop(tid); continue
        ctypes.cast(base+0x30,ctypes.POINTER(ctypes.c_uint32))[0]=0x10000B
        if k.GetThreadContext(th,base):
            f=SF(); f.pc.Offset=u64(0xF8)[0]; f.stack.Offset=u64(0x98)[0]; f.frame.Offset=u64(0xA0)[0]
            f.pc.Mode=f.stack.Mode=f.frame.Mode=3; st=[f.pc.Offset]
            while len(st)<40 and d.StackWalk64(0x8664,h,th,ctypes.byref(f),base,None,fta,gmb,None) and f.pc.Offset:
                if f.pc.Offset!=st[-1]: st.append(f.pc.Offset)
            stacks[tuple(st)]+=1
        k.ResumeThread(th)
    time.sleep(.001)
names={}; lines={}
import os
h=H(0x4242); d.SymSetOptions(0x10|0x2); d.SymInitialize(h,os.path.dirname(os.path.abspath(sys.argv[1])).encode(),False)
d.SymLoadModuleEx.argtypes=[H,H,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint64,W.DWORD,ctypes.c_void_p,W.DWORD]; d.SymLoadModuleEx.restype=ctypes.c_uint64
exebase=EXEBASE
d.SymLoadModuleEx(h,None,os.path.abspath(sys.argv[1]).encode(),None,exebase,os.path.getsize(sys.argv[1])*2,None,0)
sysnames={}

def name(a):
    if a not in names:
        s=SI(); s.SizeOfStruct=88; s.MaxNameLen=499; x=ctypes.c_uint64()
        names[a]=s.Name.decode() if d.SymFromAddr(h,a,ctypes.byref(x),ctypes.byref(s)) else max([(m,q) for m,q in MODS if m<=a],default=(0,'?'))[1]
    return names[a]

d.SymAddrIncludeInlineTrace.argtypes=[H,ctypes.c_uint64]; d.SymQueryInlineTrace.argtypes=[H,ctypes.c_uint64,W.DWORD,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p]
d.SymFromInlineContext.argtypes=[H,ctypes.c_uint64,W.ULONG,ctypes.c_void_p,ctypes.c_void_p]
d.SymGetLineFromInlineContext.argtypes=[H,ctypes.c_uint64,W.ULONG,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p]
import re
def tidy(n):
    n=n.replace('fastflyer_tools::construct::','')
    return re.sub(r'<.*','',n) if not n.startswith('<') else n
exp={}
def expand(a):
    """[(name,line)] innermost first"""
    if a in exp: return exp[a]
    out=[]; n=d.SymAddrIncludeInlineTrace(h,a)
    if n:
        c=W.DWORD(); f=W.DWORD()
        if d.SymQueryInlineTrace(h,a,0,a,a,ctypes.byref(c),ctypes.byref(f)):
            for q in range(n):
                s=SI(); s.SizeOfStruct=88; s.MaxNameLen=499; x=ctypes.c_uint64(); l=LN(); l.SizeOfStruct=ctypes.sizeof(l); y=W.DWORD()
                nm=s.Name.decode() if d.SymFromInlineContext(h,a,c.value+q,ctypes.byref(x),ctypes.byref(s)) else '?'
                d.SymGetLineFromInlineContext(h,a,c.value+q,0,ctypes.byref(y),ctypes.byref(l))
                out.append((tidy(nm),(l.FileName or b'?').decode().replace(chr(92),'/').split('/')[-1]+':'+str(l.LineNumber)))
    l=LN(); l.SizeOfStruct=ctypes.sizeof(l); y=W.DWORD()
    # outer frame line
    if n and out:
        ctx=c.value+n
        d.SymGetLineFromInlineContext(h,a,ctx,0,ctypes.byref(y),ctypes.byref(l))
    else: d.SymGetLineFromAddr64(h,a,ctypes.byref(y),ctypes.byref(l))
    out.append((tidy(name(a)),(l.FileName or b'?').decode().replace(chr(92),'/').split('/')[-1]+':'+str(l.LineNumber)))
    exp[a]=out; return out
WAITPC=collections.Counter()
for st,c in stacks.items(): WAITPC[st[0]]+=c
ex,inc,ln,own=[collections.Counter() for _ in range(4)]; tot=blocked=0
SRC=re.compile(r'(place|price|glue|board|build|search|squeeze|free|ties|costs|around|symmetry|loads|joints|known|points|tables|crew|mates|bits)\.rs')
for st,c in stacks.items():
    ns=[name(a) for a in st]+['','']
    if ns[0]=='ntdll.dll' and ns[1] in('KERNELBASE.dll','ntdll.dll') and not any('alloc' in x.lower() or 'heap' in x.lower() for x in ns[1:4]) and WAITPC[st[0]]>0.02*sum(stacks.values()): blocked+=c; continue
    fr=[]
    for q,a in enumerate(st): fr+=expand(a if q==0 else a-1)
    if any('mpmc' in x[0] or 'mpsc' in x[0] and 'recv' in x[0].lower() for x in fr[:25]) and fr[0][0].endswith('.dll'): blocked+=c; continue
    tot+=c
    alloc=any(('alloc' in x[0].lower() and 'raw_vec' not in x[0]) for x in fr[:6]) and fr[0][0].endswith('.dll') or fr[0][0]=='ntdll.dll'
    ex[('HEAP ' if alloc else '')+fr[0][0]]+=c
    mine=[x for x in fr if SRC.match(x[1])]
    if mine:
        own[re.sub(r'(::closure.*|::async.*)','',mine[0][0])]+=c
        ln[mine[0][1]+(' HEAP' if alloc else '')]+=c
    for x in {re.sub(r'(::closure.*|::async.*)','',x[0]) for x in fr}: inc[x]+=c
print('samples',tot,'blocked',blocked)
def show(t,c,m):
    print('==',t)
    for x,v in c.most_common(m): print(f'{100*v/tot:5.1f}% {x}')
show('heap',collections.Counter({k:v for k,v in ex.items() if 'HEAP' in k}),6)
show('own (incl std)',own,32); show('inclusive',collections.Counter({k:v for k,v in inc.items() if 'build::' in k or 'loads::' in k}),48); show('lines',ln,70)
if len(sys.argv)>0 and os.environ.get('RAW'):
    raw_=collections.Counter()
    for st,c in stacks.items():
        if os.environ['RAW'] in name(st[0]): raw_[st[0]-exebase]+=c
    print('== raw'); 
    for a,c in sorted(raw_.items()): print(hex(a+0x140000000),c)
