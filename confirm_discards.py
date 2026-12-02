#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Confirm all pending task discards in a Milky Way Idle browser session."""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cdp import CDP, pick_page  # noqa: E402


TASK_SEL = ".RandomTask_randomTask__3B9fA"


def ev(client, expression):
    result = client.call("Runtime.evaluate", {"expression": expression, "returnByValue": True})
    value = result.get("result", {}).get("value")
    if value is None and "exceptionDetails" in result:
        raise RuntimeError(result["exceptionDetails"])
    return value


def click(client, index, tag):
    expression = f"""
    (() => {{
      const e = document.querySelectorAll('{TASK_SEL}')[{index}];
      if (!e) return null;
      const b = Array.from(e.querySelectorAll('button')).find(x => x.innerText.includes('确认放弃'));
      if (!b) return null;
      b.id = 'wb-confirm-{tag}';
      const p = b.closest('div[class*="TabPanel_tabPanel"]');
      if (p) {{
        const er = e.getBoundingClientRect();
        const pr = p.getBoundingClientRect();
        p.scrollTop += er.top - pr.top - 60;
      }}
      let r = b.getBoundingClientRect();
      if (r.top < 90 || r.bottom > window.innerHeight - 20) {{
        e.scrollIntoView({{block: 'center'}});
        r = b.getBoundingClientRect();
      }}
      return {{x: r.left + r.width / 2, y: r.top + r.height / 2, text: b.innerText.trim()}};
    }})()
    """
    point = ev(client, expression)
    if not point:
        return False
    for event in ("mousePressed", "mouseReleased"):
        client.call("Input.dispatchMouseEvent", {
            "type": event, "x": point["x"], "y": point["y"], "button": "left", "clickCount": 1,
        })
        time.sleep(0.08)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()

    page = pick_page(args.port)
    client = CDP(page["webSocketDebuggerUrl"])
    done = []
    try:
        for i in range(20):
            expression = f"document.querySelectorAll('{TASK_SEL}').length"
            count = ev(client, expression)
            if not count:
                break
            if not click(client, 0, i):
                break
            time.sleep(0.8)
            done.append(i)
        remaining = ev(client, f"""
        JSON.stringify(Array.from(document.querySelectorAll('{TASK_SEL}')).map((e, i) => ({{
          i, name: e.querySelector('div[class*="RandomTask_name"]')?.innerText.trim(),
          buttons: Array.from(e.querySelectorAll('button')).map(b => b.innerText.trim())
        }})))
        """)
        print(json.dumps({"clicked": done, "remaining": json.loads(remaining)}, ensure_ascii=False, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    main()
