"""Runs a command on some of the 20 processor cores only, children included. on_cores.py FIRST-LAST CMD ...     0-13 = 6 fast + 8 slow cores, 14-19 = 2 fast + 4 slow. Sets THREADS for render_lux.py."""
import ctypes, os, subprocess, sys
a, b = map(int, sys.argv[1].split("-")); k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p
assert k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(sum(1 << i for i in range(a, b + 1)))), "affinity not set"
os.environ["THREADS"] = str(b - a + 1); sys.exit(subprocess.call(sys.argv[2:]))
