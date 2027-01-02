"""on_cores.py FIRST COUNT COMMAND..   runs it on these threads of the computer only, also inside a box"""
import ctypes,subprocess,sys,os
from ctypes import wintypes as w
sys.path.append('../../../../tools'); import boxed
k=ctypes.WinDLL('kernel32',use_last_error=True); k.CreateJobObjectW.restype=k.GetCurrentProcess.restype=w.HANDLE; k.CreateJobObjectW.argtypes=[ctypes.c_void_p,w.LPCWSTR]
k.SetInformationJobObject.argtypes=[w.HANDLE,ctypes.c_int,ctypes.c_void_p,w.DWORD]; k.AssignProcessToJobObject.argtypes=[w.HANDLE,w.HANDLE]
job=k.CreateJobObjectW(None,None); l=boxed.Extended(); l.basic.flags=boxed.AFFINITY|boxed.END_TOGETHER; l.basic.affinity=((1<<int(sys.argv[2]))-1)<<int(sys.argv[1])
if not k.SetInformationJobObject(job,boxed.ALL_LIMITS,ctypes.byref(l),ctypes.sizeof(l)) or not k.AssignProcessToJobObject(job,k.GetCurrentProcess()): sys.exit(f'error {ctypes.get_last_error()}')
sys.exit(subprocess.call(sys.argv[3:]))
