#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Queue a Milky Way Idle production/gathering action with a finite count."""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cdp import CDP, pick_page  # noqa: E402


class Browser:
    def __init__(self, port):
        page = pick_page(port)
        self.client = CDP(page["webSocketDebuggerUrl"])
        # 窗口被其他窗口完全遮挡时页面 visibilityState=hidden，逃跑/键盘等操作发不进去；模拟前台焦点可解决
        try:
            self.client.call("Emulation.setFocusEmulationEnabled", {"enabled": True})
        except Exception:
            pass

    def close(self):
        self.client.close()

    def eval(self, expr):
        r = self.client.call("Runtime.evaluate", {
            "expression": expr, "returnByValue": True, "awaitPromise": True,
        })
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"])
        return r.get("result", {}).get("value")

    def point(self, expr, scroll=True):
        wrapped = """
        (() => {
          const e = (%s);
          if (!e) return null;
          %s
          const r = e.getBoundingClientRect();
          return {x: r.left + r.width / 2, y: r.top + r.height / 2,
                  text: (e.innerText || e.textContent || '').trim().slice(0, 80)};
        })()
        """ % (expr, "e.scrollIntoView({block:'center'});" if scroll else "")
        return self.eval(wrapped)

    def click(self, expr, scroll=True):
        p = self.point(expr, scroll=scroll)
        if not p:
            raise RuntimeError("Element not found: " + expr)
        self.client.call("Input.dispatchMouseEvent", {
            "type": "mouseMoved", "x": p["x"], "y": p["y"],
            "button": "none", "buttons": 0,
        })
        time.sleep(0.08)
        for event in ("mousePressed", "mouseReleased"):
            self.client.call("Input.dispatchMouseEvent", {
                "type": event, "x": p["x"], "y": p["y"],
                "button": "left", "buttons": 1 if event == "mousePressed" else 0,
                "clickCount": 1,
            })
            time.sleep(0.08)
        return p

    def type(self, expr, value):
        p = self.click(expr)
        self.client.call("Input.dispatchKeyEvent", {
            "type": "keyDown", "key": "a", "code": "KeyA",
            "windowsVirtualKeyCode": 65, "modifiers": 2,
        })
        self.client.call("Input.dispatchKeyEvent", {
            "type": "keyUp", "key": "a", "code": "KeyA",
            "windowsVirtualKeyCode": 65, "modifiers": 2,
        })
        self.client.call("Input.insertText", {"text": str(value)})
        time.sleep(0.2)
        return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=9222)
    ap.add_argument("--skill", required=True, help="左侧技能名，如 采摘/烹饪/冲泡")
    ap.add_argument("--subtab", default=None, help="技能面板内标签，如 咖啡/茶")
    ap.add_argument("--action", required=True, help="动作卡片名称")
    ap.add_argument("--count", type=int, required=True)
    args = ap.parse_args()

    b = Browser(args.port)
    try:
        # 关闭离线弹窗
        b.eval("""(()=>{const x=[...document.querySelectorAll('button')].find(e=>e.textContent.trim()==='关闭'&&e.closest('[class*=OfflineProgressModal]'));if(x)x.click();return 1})()""")

        # 左侧技能入口
        nav_js = """[...document.querySelectorAll('.NavigationBar_textContainer__7TdaI')].find(e=>e.querySelector('.NavigationBar_label__1uH-y')?.textContent.trim()===%s)?.parentElement""" % json.dumps(args.skill)
        b.click(nav_js)
        time.sleep(1.2)

        # 左侧导航已停在该技能上时，再点一次不会切换；右侧若停在库存页，点「技能」标签把技能面板调出来
        panel_on = "!![...document.querySelectorAll('[class*=GatheringProductionSkillPanel]')].find(e=>e.offsetParent)"
        if not b.eval(panel_on):
            tab_skill = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='技能')"""
            if b.eval("!!(%s)" % tab_skill):
                b.click(tab_skill)
                time.sleep(1.2)
            if not b.eval(panel_on):
                b.click(nav_js)
                time.sleep(1.2)
        if not b.eval(panel_on):
            raise RuntimeError("Skill panel did not open for " + args.skill)

        if args.subtab:
            tab_js = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>(e.innerText||'').trim()===%s)""" % json.dumps(args.subtab)
            b.click(tab_js)
            time.sleep(0.8)

        action_js = """[...document.querySelectorAll('*')].find(e=>e.children.length===0&&(e.textContent||'').trim()===%s&&!!e.closest('[class*=GatheringProductionSkillPanel]'))""" % json.dumps(args.action)
        b.click(action_js)
        time.sleep(1.2)

        add_js = """[...document.querySelectorAll('button')].find(e=>e.offsetParent&&(e.innerText||'').trim().startsWith('添加到队列'))"""
        start_js = """[...document.querySelectorAll('button')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='开始')"""
        has_add = b.eval("!!(%s)" % add_js)
        has_start = b.eval("!!(%s)" % start_js)
        if not (has_add or has_start):
            raise RuntimeError("Production modal not open for " + args.action)

        # 生产配装：选「所有行动」
        combo_js = """[...document.querySelectorAll('[role=combobox]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='无配装')"""
        if b.eval("!!(%s)" % combo_js):
            b.click(combo_js)
            time.sleep(1.2)
            opt_js = """[...document.querySelectorAll('[role=option]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='所有行动')"""
            for _ in range(3):
                if b.eval("!!(%s)" % opt_js):
                    break
                time.sleep(1)
            b.click(opt_js)
            time.sleep(1.5)

        count_js = """[...document.querySelectorAll('input')].find(e=>e.offsetParent&&!!e.closest('[class*=SkillActionDetail_maxActionCountInput]'))"""
        value = None
        for attempt in range(3):
            b.type(count_js, args.count)
            time.sleep(0.6)
            value = b.eval("(%s)?.value" % count_js)
            if str(value) == str(args.count):
                break
        else:
            raise RuntimeError("Count not set: got %r, expected %r" % (value, args.count))

        target_js = add_js if has_add else start_js
        p = b.click(target_js)
        time.sleep(1.2)
        print(json.dumps({"ok": True, "action": args.action, "count": args.count,
                          "mode": "queue" if has_add else "start",
                          "button": p}, ensure_ascii=False))
    finally:
        b.close()


if __name__ == "__main__":
    main()
