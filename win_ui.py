#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Minimal Windows UI automation for the isolated Chrome windows (restore/click/type)."""
import argparse
import ctypes
import time
from ctypes import wintypes

u = ctypes.windll.user32

user32 = u
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.mouse_event.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
user32.keybd_event.argtypes = [ctypes.c_ubyte, ctypes.c_ubyte, wintypes.DWORD, ctypes.c_void_p]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]


def restore(hwnd):
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    time.sleep(0.5)


def minimize(hwnd):
    user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE


def activate(hwnd):
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.3)


def click(x, y):
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.2)
    user32.mouse_event(0x0002, 0, 0, 0, None)  # LEFTDOWN
    time.sleep(0.08)
    user32.mouse_event(0x0004, 0, 0, 0, None)  # LEFTUP
    time.sleep(0.3)


def type_text(text):
    for ch in text:
        code = ord(ch)
        user32.keybd_event(0, code, 0x0004, None)  # KEYEVENTF_UNICODE down
        user32.keybd_event(0, code, 0x0004 | 0x0002, None)  # up
        time.sleep(0.02)


def enter():
    user32.keybd_event(0x0D, 0, 0, None)
    user32.keybd_event(0x0D, 0, 0x0002, None)


def esc():
    user32.keybd_event(0x1B, 0, 0, None)
    user32.keybd_event(0x1B, 0, 0x0002, None)


def alt_d():
    user32.keybd_event(0x12, 0, 0, None)
    user32.keybd_event(0x44, 0, 0, None)
    user32.keybd_event(0x44, 0, 0x0002, None)
    user32.keybd_event(0x12, 0, 0x0002, None)
    time.sleep(0.3)


def bmclick(hwnd):
    user32.SendMessageW(hwnd, 0x00F5, 0, 0)  # BM_CLICK
    time.sleep(0.5)


def client_rect(hwnd):
    r = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hwnd", type=lambda s: int(s, 16), required=True)
    ap.add_argument("--action", choices=["restore", "minimize", "activate", "click", "type", "enter", "esc", "alt_d", "bmclick", "rect"], required=True)
    ap.add_argument("--x", type=float, default=0)
    ap.add_argument("--y", type=float, default=0)
    ap.add_argument("--text", default="")
    args = ap.parse_args()
    h = args.hwnd
    if args.action == "restore":
        restore(h)
    elif args.action == "minimize":
        minimize(h)
    elif args.action == "activate":
        activate(h)
    elif args.action == "click":
        click(args.x, args.y)
    elif args.action == "type":
        type_text(args.text)
    elif args.action == "enter":
        enter()
    elif args.action == "esc":
        esc()
    elif args.action == "alt_d":
        alt_d()
    elif args.action == "bmclick":
        bmclick(h)
    elif args.action == "rect":
        r = client_rect(h)
        print({"left": r.left, "top": r.top, "w": r.right, "h": r.bottom})
    print("ok")


if __name__ == "__main__":
    main()
