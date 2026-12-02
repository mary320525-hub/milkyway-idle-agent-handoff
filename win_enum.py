#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""List windows / child windows with class names for native-dialog debugging."""
import ctypes
import sys

u = ctypes.windll.user32
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)


def title(hwnd):
    n = u.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    u.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def cls(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    u.GetClassNameW(hwnd, buf, 256)
    return buf.value


mode = sys.argv[1] if len(sys.argv) > 1 else "top"
pattern = sys.argv[2] if len(sys.argv) > 2 else ""

rows = []


def cb(hwnd, _):
    if mode == "top" and not u.IsWindowVisible(hwnd):
        return True
    t, c = title(hwnd), cls(hwnd)
    if not pattern or pattern.lower() in (t + " " + c).lower():
        rows.append((hwnd, c, t))
    return True


if mode == "child":
    parent = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x1403F4
    u.EnumChildWindows(parent, EnumProc(cb), 0)
else:
    u.EnumWindows(EnumProc(cb), 0)

for hwnd, c, t in rows:
    print(hex(hwnd), c, repr(t))
