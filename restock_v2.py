#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Robust restock: open item in grid via real mouse, then buy at lowest sell price."""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp
import market_buy as mb

PORT = 9222


def click_real(c, x, y):
    for t in ("mousePressed", "mouseReleased"):
        c.call("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y, "button": "left", "clickCount": 1})
        time.sleep(0.08)


def click_sel(c, js_finder):
    expr = js_finder if js_finder.strip().startswith("(()") else "(()=>{const e=" + js_finder + ";if(!e)return null;const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()"
    pt = mb.ev(c, expr)
    if not pt:
        raise RuntimeError("element not found: " + js_finder[:60])
    click_real(c, pt["x"], pt["y"])
    return pt


def ensure_grid(c):
    has_market = mb.ev(c, """[...document.querySelectorAll('[role=tab]')].some(e=>(e.innerText||'').trim()==='\\u5546\\u54c1\\u5217\\u8868'&&e.offsetParent)?1:0""")
    if not has_market:
        try:
            click_sel(c, """[...document.querySelectorAll('span')].find(e=>(e.textContent||'').trim()==='\\u5e02\\u573a'&&String(e.className).includes('NavigationBar_label'))?.closest('div')""")
        except RuntimeError:
            pass
        time.sleep(1.5)
    mb.ev(c, """(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='\\u5546\\u54c1\\u5217\\u8868');if(t&&t.getAttribute('aria-selected')!=='true')t.click();return 1})()""")
    time.sleep(0.6)
    b = mb.ev(c, """(()=>{const b=[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u67e5\\u770b\\u6240\\u6709\\u7269\\u54c1'&&e.offsetParent);if(b){b.click();return 1}return 0})()""")
    time.sleep(0.6)
    mb.ev(c, """(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='\\u6d88\\u8017\\u54c1');if(t&&t.getAttribute('aria-selected')!=='true')t.click();return 1})()""")
    time.sleep(0.8)


def open_detail(c, name):
    js = """(()=>{const es=[...document.querySelectorAll('svg[role=img]')].filter(e=>e.getAttribute('aria-label')===%s&&e.getBoundingClientRect().width>0&&e.getBoundingClientRect().x>150&&e.getBoundingClientRect().x<1180&&e.getBoundingClientRect().y>60);es.sort((a,b)=>Math.abs(a.getBoundingClientRect().x-470)-Math.abs(b.getBoundingClientRect().x-470));return es[0]||null})()""" % json.dumps(name)
    pt = None
    for attempt in range(10):
        pt = mb.ev(c, "(()=>{const e=" + js + ";if(!e)return null;const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()")
        if pt:
            break
        time.sleep(0.5)
    if not pt:
        raise RuntimeError("icon not found: " + name)
    # keep icon clear of the sticky tabs above (~250) and chat bar below (~540)
    info = mb.ev(c, "(()=>{const e=" + js + ";if(!e)return null;let p=e.closest('[class*=TabPanel_tabPanel]');while(p&&p.scrollHeight<=p.clientHeight+20)p=p.parentElement;const r=e.getBoundingClientRect();return {y:r.top+r.height/2,top:p?p.scrollTop:0,has:!!p}})()")
    if info and info.get("has"):
        delta = info["y"] - 350
        if abs(delta) > 30:
            new_top = max(0, info["top"] + delta)
            mb.ev(c, "(()=>{const e=" + js + ";if(!e)return 0;let p=e.closest('[class*=TabPanel_tabPanel]');while(p&&p.scrollHeight<=p.clientHeight+20)p=p.parentElement;if(p)p.scrollTop=%d;return 1})()" % new_top)
            time.sleep(0.4)
            pt = mb.ev(c, "(()=>{const e=" + js + ";if(!e)return null;const r=e.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2}})()")
    click_real(c, pt["x"], pt["y"])
    n = 0
    for _ in range(15):
        time.sleep(0.5)
        n = mb.ev(c, """[...document.querySelectorAll('button')].filter(e=>(e.innerText||'').trim()==='\\u8d2d\\u4e70'&&e.offsetParent).length""")
        if n:
            break
    if not n:
        raise RuntimeError("detail not loaded: " + name)


def buy_at_lowest(c, qty, bump=0):
    click_sel(c, """[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='\\u8d2d\\u4e70'&&e.offsetParent)""")
    time.sleep(0.6)
    if bump:
        for _ in range(bump):
            click_sel(c, """[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()==='+'&&e.offsetParent&&e.closest('[class*=Modal]'))""")
            time.sleep(0.08)
    dlg = mb.modal_text(c)
    avail_match = re.search(r"此价格可用:\\s*([\\d,KM]+)", dlg)
    price_match = re.search(r"最低\\s*-\\s*([\\d,]+)", dlg)
    if "\\u53d1\\u5e03" in dlg or "发布" in dlg:
        pass
    mb.ev(c, """(()=>{const i=[...document.querySelectorAll('input[type=text]')].find(e=>e.offsetParent&&e.value==='1');if(!i)return 0;i.id='qi';i.focus();i.select();return 1})()""")
    c.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65})
    c.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65})
    c.call("Input.insertText", {"text": str(qty)})
    time.sleep(0.3)
    setv = mb.ev(c, "document.getElementById('qi')?.value")
    if setv != str(qty):
        raise RuntimeError("qty not set: " + str(setv))
    click_sel(c, """[...document.querySelectorAll('button')].find(e=>(e.innerText||'').includes('\\u53d1\\u5e03\\u8d2d\\u4e70\\u8ba2\\u5355'))""")
    time.sleep(1)
    note = mb.ev(c, "document.body.innerText.slice(-300)")
    return {
        "qty": qty,
        "ok": "购买了" in note,
        "avail": avail_match.group(1) if avail_match else None,
        "price": price_match.group(1) if price_match else None,
        "note": note[-100:],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--qty", type=int, required=True)
    ap.add_argument("--bump", type=int, default=0, help="number of price steps above lowest")
    ap.add_argument("--port", type=int, default=PORT, help="CDP port (9222=A, 9223=B)")
    args = ap.parse_args()
    p = cdp.pick_page(args.port)
    c = cdp.CDP(p["webSocketDebuggerUrl"])
    try:
        before = mb.inv_count(c, args.name)
        ensure_grid(c)
        open_detail(c, args.name)
        r = buy_at_lowest(c, args.qty, args.bump)
        after = mb.inv_count(c, args.name)
        print(json.dumps({"name": args.name, "before": before, "target_qty": args.qty, "after": after, **r}, ensure_ascii=False))
    finally:
        c.close()


if __name__ == "__main__":
    main()
