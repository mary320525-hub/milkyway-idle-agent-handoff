#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Minimal CDP helper for the local Milky Way Idle browser sessions."""
import argparse
import base64
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "deps"))
import websocket  # noqa: E402


def http_json(port, path):
    last_error = None
    for host in ("[::1]", "127.0.0.1"):
        try:
            with urllib.request.urlopen(f"http://{host}:{port}{path}", timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            last_error = exc
    raise last_error


def pick_page(port, url_contains=None):
    targets = http_json(port, "/json/list")
    pages = [t for t in targets if t.get("type") == "page"]
    if url_contains:
        pages = [t for t in pages if url_contains in t.get("url", "")]
    if not pages:
        raise RuntimeError("No matching page target")
    return pages[0]


class CDP:
    def __init__(self, ws_url, timeout=30):
        self.ws = websocket.create_connection(ws_url, timeout=timeout)
        self.next_id = 0

    def call(self, method, params=None, timeout=30):
        self.next_id += 1
        request_id = self.next_id
        self.ws.send(json.dumps({"id": request_id, "method": method, "params": params or {}}))
        deadline = time.time() + timeout
        while time.time() < deadline:
            raw = self.ws.recv()
            message = json.loads(raw)
            if message.get("id") == request_id:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message.get("result", {})
        raise TimeoutError(f"CDP call timed out: {method}")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--action", choices=["url", "title", "eval", "screenshot", "navigate", "click", "wheel"], required=True)
    parser.add_argument("--url", default=None)
    parser.add_argument("--js", default=None)
    parser.add_argument("--selector", default=None)
    parser.add_argument("--delta", default=None)
    parser.add_argument("--no-scroll", action="store_true")
    parser.add_argument("--out", default=None)
    parser.add_argument("--match", default=None)
    args = parser.parse_args()

    page = pick_page(args.port, args.match)
    client = CDP(page["webSocketDebuggerUrl"])
    try:
        if args.action == "url":
            result = client.call("Runtime.evaluate", {"expression": "location.href", "returnByValue": True})
            print(json.dumps(result.get("result", {}).get("value"), ensure_ascii=False))
        elif args.action == "title":
            result = client.call("Runtime.evaluate", {"expression": "document.title", "returnByValue": True})
            print(json.dumps(result.get("result", {}).get("value"), ensure_ascii=False))
        elif args.action == "eval":
            result = client.call("Runtime.evaluate", {"expression": args.js, "returnByValue": True, "awaitPromise": True})
            value = result.get("result", {}).get("value")
            if value is None and "exceptionDetails" in result:
                raise RuntimeError(result["exceptionDetails"])
            print(json.dumps(value, ensure_ascii=False, indent=2))
        elif args.action == "navigate":
            client.call("Page.navigate", {"url": args.url})
            time.sleep(2)
            print(json.dumps({"ok": True, "url": args.url}, ensure_ascii=False))
        elif args.action == "click":
            expression = """
            (() => {
              const e = document.querySelector(%s);
              if (!e) return null;
              if (!%s) e.scrollIntoView({block: 'center'});
              const r = e.getBoundingClientRect();
              return {x: r.left + r.width / 2, y: r.top + r.height / 2, text: (e.innerText || '').trim()};
            })()
            """ % (json.dumps(args.selector), json.dumps(args.no_scroll))
            point = client.call("Runtime.evaluate", {"expression": expression, "returnByValue": True}).get("result", {}).get("value")
            if not point:
                raise RuntimeError(f"Selector not found: {args.selector}")
            for event in ("mousePressed", "mouseReleased"):
                client.call("Input.dispatchMouseEvent", {
                    "type": event, "x": point["x"], "y": point["y"],
                    "button": "left", "clickCount": 1,
                })
                time.sleep(0.1)
            print(json.dumps({"ok": True, "point": point}, ensure_ascii=False))
        elif args.action == "wheel":
            rect_js = """
            (() => {
              const e = document.querySelector(%s);
              if (!e) return null;
              const r = e.getBoundingClientRect();
              return {x: r.left + r.width / 2, y: r.top + r.height / 2};
            })()
            """ % json.dumps(args.selector)
            point = client.call("Runtime.evaluate", {"expression": rect_js, "returnByValue": True}).get("result", {}).get("value")
            if not point:
                raise RuntimeError(f"Selector not found: {args.selector}")
            client.next_id += 1
            client.ws.send(json.dumps({
                "id": client.next_id,
                "method": "Input.dispatchMouseEvent",
                "params": {
                    "type": "mouseWheel", "x": point["x"], "y": point["y"],
                    "deltaX": 0, "deltaY": float(args.delta or 300),
                },
            }))
            time.sleep(0.6)
            print(json.dumps({"ok": True, "point": point}, ensure_ascii=False))
        elif args.action == "screenshot":
            result = client.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
            data = base64.b64decode(result["data"])
            out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot.png")
            with open(out, "wb") as handle:
                handle.write(data)
            print(json.dumps({"ok": True, "path": out, "bytes": len(data)}, ensure_ascii=False))
    finally:
        client.close()


if __name__ == "__main__":
    main()
