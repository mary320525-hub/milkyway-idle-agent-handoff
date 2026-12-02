#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Refresh Milky Way Idle offline timers by visiting every character slot."""
import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cdp import CDP, pick_page  # noqa: E402

BASE = "https://www.milkywayidle.com"


def jstr(value):
    return json.dumps(value, ensure_ascii=False)


def ev(client, expression):
    result = client.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
    value = result.get("result", {}).get("value")
    if value is None and "exceptionDetails" in result:
        raise RuntimeError(result["exceptionDetails"])
    return value


def go(client, url, wait=2.0):
    client.call("Page.navigate", {"url": url})
    time.sleep(wait)


def read_slots(client):
    expression = """
    JSON.stringify(Array.from(document.querySelectorAll('a[href^="/game?characterId="]')).map(a => {
      const slot = a.querySelector('div[class*="count"]')?.innerText || '';
      const nameEl = a.querySelector('[data-name]');
      const status = a.querySelector('div[class*="status"]')?.innerText || '';
      return {slot, name: nameEl?.getAttribute('data-name') || nameEl?.innerText || '', status, href: a.getAttribute('href')};
    }))
    """
    # 新开浏览器首次渲染较慢，等角色卡片真正出现再读
    for _ in range(8):
        slots = json.loads(ev(client, expression))
        if slots:
            return slots
        time.sleep(1)
    return []


def read_game(client):
    expression = """
    JSON.stringify({
      url: location.href,
      text: document.body.innerText.slice(0, 1200),
      disconnected: document.body.innerText.includes('Disconnected')
    })
    """
    return json.loads(ev(client, expression))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--dwell", type=int, default=10)
    parser.add_argument("--names", default="", help="Comma-separated expected names for verification")
    args = parser.parse_args()

    page = pick_page(args.port)
    client = CDP(page["webSocketDebuggerUrl"])
    expected = [n.strip() for n in args.names.split(",") if n.strip()]
    try:
        go(client, BASE + "/characterSelect", 2.5)
        before = read_slots(client)
        after = []

        for index, slot in enumerate(before):
            name = slot["name"]
            if expected and name not in expected:
                continue
            go(client, BASE + slot["href"], 2.5)
            time.sleep(args.dwell)
            state = read_game(client)
            if state["disconnected"]:
                client.call("Page.reload", {"ignoreCache": False})
                time.sleep(args.dwell)
                state = read_game(client)
            match = re.search(r"总等级:\s*(\d+)", state["text"])
            verified = {
                "slot": slot["slot"],
                "name": name,
                "entered": name in state["text"],
                "level": match.group(1) if match else None,
                "url": state["url"],
            }
            go(client, BASE + "/characterSelect", 2.5)
            after.append(verified)

        final_slots = read_slots(client)
        print(json.dumps({"before": before, "visited": after, "after": final_slots}, ensure_ascii=False, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    main()
