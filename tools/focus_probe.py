"""One-shot OS focus metadata on rejected captures; no titles or input are read."""
import os
from pathlib import PureWindowsPath
import sys


def foreground_process():
    if sys.platform!='win32':return dict(supported=False)
    try:
        import ctypes
        from ctypes import wintypes as w
        user=ctypes.WinDLL('user32',use_last_error=True);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        user.GetForegroundWindow.restype=w.HWND
        user.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
        handle=user.GetForegroundWindow();pid=w.DWORD()
        user.GetWindowThreadProcessId(handle,ctypes.byref(pid))
        result=dict(supported=True,foreground_pid=pid.value,benchmark_pid=os.getpid(),
            same_process=pid.value==os.getpid(),process_name=None)
        kernel.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];kernel.OpenProcess.restype=w.HANDLE
        kernel.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,ctypes.POINTER(w.DWORD)]
        kernel.CloseHandle.argtypes=[w.HANDLE]
        process=kernel.OpenProcess(0x1000,False,pid.value)
        if process:
            try:
                length=w.DWORD(32768);buffer=ctypes.create_unicode_buffer(length.value)
                if kernel.QueryFullProcessImageNameW(process,0,buffer,ctypes.byref(length)):
                    result['process_name']=PureWindowsPath(buffer.value).name
            finally:kernel.CloseHandle(process)
        return result
    except (OSError,AttributeError):return dict(supported=False)
