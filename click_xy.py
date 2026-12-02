#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Dispatch a real CDP mouse click at fixed viewport coordinates."""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cdp import CDP, pick_page  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--x", type=float, required=True)
    ap.add_argument("--y", type=float, required=True)
    args = ap.parse_args()

    page = pick_page(args.port)
    client = CDP(page["webSocketDebuggerUrl"])
    try:
        client.call("Input.dispatchMouseEvent", {
            "type": "mouseMoved", "x": args.x, "y": args.y,
            "button": "none", "buttons": 0,
        })
        time.sleep(0.1)
        for event in ("mousePressed", "mouseReleased"):
            client.call("Input.dispatchMouseEvent", {
                "type": event, "x": args.x, "y": args.y,
                "button": "left", "buttons": 1 if event == "mousePressed" else 0,
                "clickCount": 1,
            })
            time.sleep(0.1)
        print(json.dumps({"ok": True, "x": args.x, "y": args.y}, ensure_ascii=False))
    finally:
        client.close()


if __name__ == "__main__":
    main()
