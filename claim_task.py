#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Claim one completed task via keyboard Enter, with network logging."""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cdp import CDP, pick_page

port = int(sys.argv[1]) if len(sys.argv) > 1 else 9222
page = pick_page(port)
c = CDP(page["webSocketDebuggerUrl"])

# focus first claimable task's button
focus_expr = r'''(() => {
  const b = [...document.querySelectorAll('.RandomTask_randomTask__3B9fA')]
    .find(e => [...e.querySelectorAll('button')].some(x => x.innerText.trim() === '领取奖励'))
    ?.querySelector('button');
  if (!b) return null;
  b.scrollIntoView({block: 'center'});
  b.focus();
  return {focused: document.activeElement === b,
          name: b.closest('[class*=RandomTask_randomTask]')?.querySelector('div[class*=RandomTask_name]')?.innerText};
})()'''
r = c.call("Runtime.evaluate", {"expression": focus_expr, "returnByValue": True})
print("focus:", json.dumps(r.get("result", {}).get("value"), ensure_ascii=False))
time.sleep(0.5)

# Enter key
c.call("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
c.call("Input.dispatchKeyEvent", {"type": "char", "text": "\r", "key": "Enter", "code": "Enter"})
c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
time.sleep(5)

check_expr = r'''(() => {
  const t = document.body.innerText;
  const m = t.match(/累计任务积分:\s*([\d,]+)/);
  const ts = [...document.querySelectorAll('.RandomTask_randomTask__3B9fA')];
  return {total: m ? m[1] : null,
          remain: ts.filter(e => [...e.querySelectorAll('button')].some(b => b.innerText.trim() === '领取奖励')).length,
          connecting: t.includes('正在连接到服务')};
})()'''
r = c.call("Runtime.evaluate", {"expression": check_expr, "returnByValue": True})
print("after:", json.dumps(r.get("result", {}).get("value"), ensure_ascii=False))
c.close()
