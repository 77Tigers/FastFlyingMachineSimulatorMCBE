"""Runs a command so that it cannot take the computer over: boxed.py [--gb 6] [--threads 12] COMMAND..
Everything that it starts counts together: at most so much memory (whoever asks for more gets an error, other programs notice nothing), only so many threads, low priority, and all of it ends when this ends.
Only one box runs at a time, so two of them never add up; a second one waits for the first."""
import argparse, ctypes, os, subprocess, sys, time
from ctypes import wintypes as w


class Basic(ctypes.Structure):
    _fields_ = [('process_time', ctypes.c_int64), ('job_time', ctypes.c_int64), ('flags', w.DWORD), ('least_set', ctypes.c_size_t), ('most_set', ctypes.c_size_t), ('processes', w.DWORD), ('affinity', ctypes.c_size_t), ('priority', w.DWORD), ('scheduling', w.DWORD)]


class Extended(ctypes.Structure):
    _fields_ = [('basic', Basic), ('io', ctypes.c_uint64 * 6), ('process_memory', ctypes.c_size_t), ('job_memory', ctypes.c_size_t), ('peak_process', ctypes.c_size_t), ('peak_job', ctypes.c_size_t)]


AFFINITY, PRIORITY, JOB_MEMORY, END_TOGETHER = 0x10, 0x20, 0x200, 0x2000
BELOW_NORMAL, ALL_LIMITS, TAKEN = 0x4000, 9, 183


def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg.add_argument('--gb', type=float, default=6)
    arg.add_argument('--threads', type=int, default=12)
    arg.add_argument('command', nargs=argparse.REMAINDER)
    a = arg.parse_args()
    if sys.platform != 'win32':
        sys.exit('boxed.py: only for Windows')
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateJobObjectW.restype = k.CreateMutexW.restype = k.GetCurrentProcess.restype = w.HANDLE
    k.CreateMutexW.argtypes = [ctypes.c_void_p, w.BOOL, w.LPCWSTR]
    k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    k.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    turn = k.CreateMutexW(None, False, 'fastflyer_boxed')
    if a.gb > SMALL and k.WaitForSingleObject(turn, 0) not in (0, 0x80):
        print('boxed.py: another box is running, this one waits', file=sys.stderr, flush=True)
        k.WaitForSingleObject(turn, 0xFFFFFFFF)
    job, limits = k.CreateJobObjectW(None, None), Extended()
    limits.basic.flags = AFFINITY | PRIORITY | JOB_MEMORY | END_TOGETHER
    limits.basic.affinity = (1 << min(a.threads, os.cpu_count())) - 1
    limits.basic.priority = BELOW_NORMAL
    limits.job_memory = int(a.gb * 2 ** 30)
    if not k.SetInformationJobObject(job, ALL_LIMITS, ctypes.byref(limits), ctypes.sizeof(limits)) or not k.AssignProcessToJobObject(job, k.GetCurrentProcess()):
        sys.exit(f'boxed.py: Windows refused the limits, error {ctypes.get_last_error()}')
    code = subprocess.run(a.command).returncode
    k.QueryInformationJobObject(job, ALL_LIMITS, ctypes.byref(limits), ctypes.sizeof(limits), None)
    print(f'boxed.py: at most {limits.peak_job / 2 ** 30:.1f} of {a.gb:g} GB used', file=sys.stderr, flush=True)
    # The box closes with this process, so what is still running in it ends now.
    sys.exit(code)


SMALL = 1  # GB: a box of at most this size does not wait for others

if __name__ == '__main__':
    main()
