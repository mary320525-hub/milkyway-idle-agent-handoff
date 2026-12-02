#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Ironman restock driver (A account, port 9222).
usage: ironbull_restock.py <cmd> <cid> [...]
  peek     <cid>                 hover the "+N 队列" button and list queued actions + team tab buttons
  ready    <cid>                 battle tab -> 我的队伍 -> click 队列准备就绪, then peek
  flee     <cid>                 click 逃跑 and confirm
  clear    <cid>                 clear the whole action queue (confirm dialog), then peek
  status   <cid>                 in battle? loadout equipped? queue list
"""
import json
import sys
import time

sys.path.insert(0, ROOT)
from queue_prod import Browser  # noqa: E402

QBTN = r"""[...document.querySelectorAll('button,div')].filter(e=>e.offsetParent&&/^\+\d+\s*队列/.test((e.innerText||'').trim())).sort((a,b)=>a.innerText.length-b.innerText.length)[0]"""
TIP = r"""(()=>{const tips=[...document.querySelectorAll('[role=tooltip]')].filter(e=>e.offsetParent&&/行动队列/.test(e.innerText));return tips.length?tips.map(t=>t.innerText.replace(/\n/g,' | ')):null})()"""


def nav(b, skill):
    js = """[...document.querySelectorAll('.NavigationBar_textContainer__7TdaI')].find(e=>e.querySelector('.NavigationBar_label__1uH-y')?.textContent.trim()===%s)?.parentElement""" % json.dumps(skill)
    b.click(js)
    time.sleep(1.2)


def tab(b, name):
    js = """[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()===%s)""" % json.dumps(name)
    if b.eval("!!(%s)" % js):
        b.click(js)
        time.sleep(1.2)
        return True
    return False


def popup(b):
    b.eval("""(()=>{const x=[...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.textContent.trim()==='关闭'&&e.closest('[class*=OfflineProgressModal]'));if(x)x.click();return 1})()""")
    time.sleep(0.4)


def open(cid):
    b = Browser(9222)
    b.client.call("Page.navigate", {"url": "https://www.milkywayidle.com/game?characterId=%s" % cid})
    time.sleep(8)
    b.client.call("Page.bringToFront")
    time.sleep(0.8)
    popup(b)
    return b


def queue_list(b):
    q = b.eval("(() => { const e = (%s); if (!e) return null; const r = e.getBoundingClientRect(); return {x: r.x + r.width / 2, y: r.y + r.height / 2}; })()" % QBTN)
    if not q:
        return []
    b.client.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": q["x"] - 3, "y": q["y"] - 3})
    time.sleep(0.3)
    b.client.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": q["x"], "y": q["y"]})
    time.sleep(1.3)
    t = b.eval(TIP)
    b.client.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": q["x"], "y": q["y"] - 60})
    return t


def in_battle(b):
    return bool(b.eval("""!![...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.innerText.trim()==='逃跑')"""))


def peek(cid):
    b = open(cid)
    try:
        print("inBattle", in_battle(b))
        print("queue", json.dumps(queue_list(b), ensure_ascii=False))
    finally:
        b.close()


def team_tab(b):
    nav(b, "战斗")
    if not tab(b, "我的队伍"):
        raise RuntimeError("我的队伍 tab not found")


def ready(cid):
    b = open(cid)
    try:
        team_tab(b)
        js = """[...document.querySelectorAll('button')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='队列准备就绪')"""
        if not b.eval("!!(%s)" % js):
            raise RuntimeError("队列准备就绪 button not found")
        b.click(js)
        time.sleep(1.5)
        print("queue", json.dumps(queue_list(b), ensure_ascii=False))
    finally:
        b.close()


def flee(cid):
    b = open(cid)
    try:
        nav(b, "战斗")
        js = """[...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.innerText.trim()==='逃跑')"""
        if not b.eval("!!(%s)" % js):
            print("not in battle")
            return
        b.click(js)
        time.sleep(1.2)
        btns = b.eval(r"""[...document.querySelectorAll('[role=tooltip] button,[role=dialog] button,[class*=Modal] button')].filter(e=>e.offsetParent).map(e=>e.innerText.trim())""")
        print("dialog buttons", btns)
        ok = """[...document.querySelectorAll('[role=tooltip] button,[role=dialog] button,[class*=Modal] button')].find(e=>e.offsetParent&&e.innerText.trim()==='确定'&&!e.disabled)"""
        if b.eval("!!(%s)" % ok):
            b.click(ok, scroll=False)
            time.sleep(2.5)
        else:
            print("confirm button not found")
            return
        print("inBattle after", in_battle(b))
        print("queue", json.dumps(queue_list(b), ensure_ascii=False))
    finally:
        b.close()


def expand_queue(b):
    b.click(QBTN, scroll=False)
    time.sleep(1.0)


def clear(cid):
    b = open(cid)
    try:
        print("before", json.dumps(queue_list(b), ensure_ascii=False))
        expand_queue(b)
        js = """[...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.innerText.trim()==='清空队列')"""
        if not b.eval("!!(%s)" % js):
            print("no 清空队列 button")
            return
        b.click(js, scroll=False)
        time.sleep(1)
        btns = b.eval(r"""[...document.querySelectorAll('[role=dialog] button,[class*=Modal] button,[role=tooltip] button')].filter(e=>e.offsetParent).map(e=>e.innerText.trim())""")
        print("dialog buttons", btns)
        ok = """[...document.querySelectorAll('[role=dialog] button,[class*=Modal] button,[role=tooltip] button')].find(e=>e.offsetParent&&/^(清空队列|确认|确定)$/.test(e.innerText.trim())&&!e.disabled)"""
        if b.eval("!!(%s)" % ok):
            b.click(ok, scroll=False)
            time.sleep(1.5)
        else:
            print("no confirm button")
            return
        stop = """[...document.querySelectorAll('button')].find(e=>e.offsetParent&&e.innerText.trim()==='停止')"""
        if b.eval("!!(%s)" % stop):
            b.click(stop, scroll=False)
            time.sleep(1)
            ok2 = """[...document.querySelectorAll('[role=dialog] button,[class*=Modal] button,[role=tooltip] button')].find(e=>e.offsetParent&&/^(确认|确定)$/.test(e.innerText.trim())&&!e.disabled)"""
            if b.eval("!!(%s)" % ok2):
                b.click(ok2, scroll=False)
                time.sleep(1.5)
        print("stopped", not b.eval("!!(%s)" % stop))
        print("after", json.dumps(queue_list(b), ensure_ascii=False))
    finally:
        b.close()


def status(cid):
    b = open(cid)
    try:
        print("inBattle", in_battle(b))
        print("queue", json.dumps(queue_list(b), ensure_ascii=False))
        if tab(b, "配装"):
            print(b.eval(r"""(()=>{const t=[...document.querySelectorAll('[class*=MuiTab-root]')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='配装');let p=t;for(let i=0;i<7;i++)p=p.parentElement;return p.innerText.replace(/\n/g,' | ').slice(0,500)})()"""))
    finally:
        b.close()


if __name__ == "__main__":
    cmd, cid = sys.argv[1], sys.argv[2]
    {"peek": peek, "ready": ready, "flee": flee, "clear": clear, "status": status}[cmd](cid)
