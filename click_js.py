#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Dispatch a real CDP mouse click on an element found by a JS expression."""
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
    ap.add_argument("--js", required=True, help="JS expression returning the target element")
    ap.add_argument("--no-scroll", action="store_true")
    args = ap.parse_args()

    page = pick_page(args.port)
    client = CDP(page["webSocketDebuggerUrl"])
    try:
        expr = """
        (() => {
          const e = (%s);
          if (!e) return null;
          if (!%s) e.scrollIntoView({block: 'center'});
          const r = e.getBoundingClientRect();
          return {x: r.left + r.width / 2, y: r.top + r.height / 2,
                  text: (e.innerText || e.textContent || '').trim().slice(0, 60)};
        })()
        """ % (args.js, json.dumps(args.no_scroll))
        result = client.call("Runtime.evaluate", {"expression": expr, "returnByValue": True})
        point = result.get("result", {}).get("value")
        if not point:
            raise RuntimeError("Element not found: " + args.js)
        client.call("Input.dispatchMouseEvent", {
            "type": "mouseMoved", "x": point["x"], "y": point["y"],
            "button": "none", "buttons": 0,
        })
        time.sleep(0.1)
        for event in ("mousePressed", "mouseReleased"):
            client.call("Input.dispatchMouseEvent", {
                "type": event, "x": point["x"], "y": point["y"],
                "button": "left", "buttons": 1 if event == "mousePressed" else 0,
                "clickCount": 1,
            })
            time.sleep(0.1)
        print(json.dumps({"ok": True, "point": point}, ensure_ascii=False))
    finally:
        client.close()


if __name__ == "__main__":
    main()
