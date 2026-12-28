"""在看不見的獨立桌面執行指令，測試視窗不會跳到使用者面前。用法：python quiet.py 程式 [參數...]"""
import ctypes as c, msvcrt, os, subprocess, sys
from ctypes import wintypes as w

class SI(c.Structure):
    _fields_ = [("cb", w.DWORD), ("r", w.LPWSTR), ("desk", w.LPWSTR), ("title", w.LPWSTR)] + \
        [(n, w.DWORD) for n in ("x", "y", "xs", "ys", "xc", "yc", "fill", "flags")] + \
        [("show", w.WORD), ("cb2", w.WORD), ("r2", c.c_void_p), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]

class PI(c.Structure):
    _fields_ = [("p", w.HANDLE), ("t", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]

def main(args):
    k, u = c.WinDLL("kernel32", use_last_error=True), c.WinDLL("user32", use_last_error=True)
    u.CreateDesktopW.restype = w.HANDLE
    u.CreateDesktopW.argtypes = [w.LPCWSTR, c.c_void_p, c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
    k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    k.GetExitCodeProcess.argtypes = [w.HANDLE, c.POINTER(w.DWORD)]
    k.SetHandleInformation.argtypes = [w.HANDLE, w.DWORD, w.DWORD]
    desk = f"needle-tests-{os.getpid()}"  # 每次一個桌面，同時跑才不會互搶焦點
    if not u.CreateDesktopW(desk, None, None, 0, 0x10000000, None):
        raise c.WinError(c.get_last_error())  # 寧可失敗，也不要退回使用者的桌面
    s, p, code = SI(), PI(), w.DWORD(1)
    s.cb, s.desk, s.flags = c.sizeof(s), "WinSta0\\" + desk, 0x100
    hs = [msvcrt.get_osfhandle(f.fileno()) for f in (sys.stdin, sys.stdout, sys.stderr)]
    for h in hs:
        k.SetHandleInformation(h, 1, 1)
    s.i, s.o, s.e = hs
    cmd = c.create_unicode_buffer(subprocess.list2cmdline(args))
    if not k.CreateProcessW(None, cmd, None, None, True, 0x08000000, None, None, c.byref(s), c.byref(p)):
        raise c.WinError(c.get_last_error())
    k.WaitForSingleObject(p.p, 0xFFFFFFFF)
    k.GetExitCodeProcess(p.p, c.byref(code))
    return code.value

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
