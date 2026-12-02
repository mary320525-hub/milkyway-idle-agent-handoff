#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Sell items on the Milky Way Idle market by creating sell listings (never to merchants).

Verified flow per item:
  view-all -> search -> click first grid icon -> verify panel title -> 新出售挂牌
  -> 最多 -> verify qty -> 发布出售挂牌 -> verify listing count grew
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp
import market_buy as mb
import restock_v2 as rv

PORT = 9222
_argv_port = None
SEARCH_INPUT = "(()=>[...document.querySelectorAll('input')].find(e=>e.offsetParent&&e.placeholder==='物品搜索'&&e.getBoundingClientRect().x<600))()"


def click_real(c, x, y):
    for t in ("mousePressed", "mouseReleased"):
        c.call("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y, "button": "left", "clickCount": 1})
        time.sleep(0.06)


def pt_of(c, finder):
    return mb.ev(c, "(()=>{const e=" + finder + ";if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")


def find_btn(text, exact=True):
    if exact:
        return "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').trim()===%s&&e.offsetParent)" % json.dumps(text)
    return "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').includes(%s)&&e.offsetParent)" % json.dumps(text)


def click_btn(c, text, exact=True):
    p = pt_of(c, find_btn(text, exact))
    if not p:
        return False
    click_real(c, p["x"], p["y"])
    return True


def ensure_market(c):
    has = mb.ev(c, "[...document.querySelectorAll('[role=tab]')].some(e=>(e.innerText||'').trim()==='商品列表'&&e.offsetParent)?1:0")
    if not has:
        try:
            rv.click_sel(c, "[...document.querySelectorAll('span')].find(e=>(e.textContent||'').trim()==='市场'&&String(e.className).includes('NavigationBar_label'))?.closest('div')")
        except RuntimeError:
            pass
        time.sleep(1.8)
    mb.ev(c, "(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim()==='商品列表'&&e.offsetParent);if(t&&t.getAttribute('aria-selected')!=='true')t.click();return 1})()")
    time.sleep(0.6)


def set_search(c, text):
    p = pt_of(c, SEARCH_INPUT)
    if not p:
        raise RuntimeError("search input missing")
    click_real(c, p["x"], p["y"])
    time.sleep(0.2)
    got = mb.ev(
        c,
        """(()=>{const i=[...document.querySelectorAll('input')].find(e=>e.offsetParent&&e.placeholder==='物品搜索'&&e.getBoundingClientRect().x<600);if(!i)return 0;
const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
s.call(i,%s);i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}));return i.value})()""" % json.dumps(text),
    )
    time.sleep(1.0)
    return got == text


def panel_title(c):
    return mb.ev(c, "(()=>{const es=[...document.querySelectorAll('svg[role=img]')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.x>600&&r.x<800&&r.y>225&&r.y<305});return es.length?es[0].getAttribute('aria-label'):null})()")


def listing_count(c):
    return mb.ev(c, "(()=>{const t=[...document.querySelectorAll('[role=tab]')].find(e=>(e.innerText||'').trim().startsWith('我的挂牌'));if(!t)return -1;const m=(t.innerText||'').match(/(\\d+)/);return m?parseInt(m[1],10):-1})()")


def wait_icon(c, name, timeout=3.5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        p = mb.ev(c, "(()=>{const es=[...document.querySelectorAll('svg[role=img]')].filter(e=>e.getAttribute('aria-label')===%s&&e.getBoundingClientRect().width>0&&e.getBoundingClientRect().x>150&&e.getBoundingClientRect().x<620&&e.getBoundingClientRect().y>240);const e=es[0];if(!e)return null;const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()" % json.dumps(name))
        if p:
            return p
        time.sleep(0.3)
    return None


def wait_title(c, name, timeout=4.0):
    # 用与 panel_title 相同的几何范围（详情主图标 x≈600-800, y≈225-305）。
    # 旧版范围 x>620&&y>180 会漏判真实图标位置，导致误报 panel=None。
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = panel_title(c)
        if last == name:
            return last
        time.sleep(0.3)
    return last


def sell_one(c, name):
    for _ in range(3):
        if click_btn(c, "查看所有物品"):
            time.sleep(1.0)
    time.sleep(0.5)
    if not set_search(c, name):
        return {"item": name, "skip": "search failed"}
    ip = None
    title = None
    for attempt in range(4):
        ip = wait_icon(c, name)
        if not ip:
            time.sleep(0.8)
            continue
        click_real(c, ip["x"], ip["y"])
        title = wait_title(c, name, 3.0)
        if title == name:
            break
        time.sleep(1.0)
    if title != name:
        return {"item": name, "skip": "panel=%s" % title}

    nb = pt_of(c, "[...document.querySelectorAll('button')].find(e=>(e.innerText||'').includes('新出售挂牌')&&e.offsetParent&&!e.disabled)")
    if not nb:
        return {"item": name, "skip": "listing disabled (iron cow / limit)"}
    click_real(c, nb["x"], nb["y"])
    time.sleep(1.3)
    dlg = mb.modal_text(c) or ""
    if "数量" not in dlg:
        return {"item": name, "skip": "no listing dialog"}

    click_btn(c, "最多")
    time.sleep(0.7)
    dlg = mb.modal_text(c) or ""
    qty = mb.ev(c, "(()=>{const i=[...document.querySelectorAll('input')].filter(e=>e.offsetParent&&e.getBoundingClientRect().x>600&&e.getBoundingClientRect().x<900);return i.length?i[0].value:null})()")
    if not qty or qty in ("0", "1") and "你有: 1" not in dlg:
        pass
    price_m = re.search(r"最佳出售报价:\s*([\d,]+)", dlg)
    if not qty or qty == "0":
        click_btn(c, "取消")
        return {"item": name, "skip": "qty 0"}
    before = listing_count(c)
    if not click_btn(c, "发布出售挂牌"):
        return {"item": name, "skip": "publish button missing"}
    ok = False
    note = ""
    deadline = time.time() + 5.0
    while time.time() < deadline:
        time.sleep(0.6)
        note = mb.ev(c, "document.body.innerText.slice(-280)") or ""
        if ("出售挂牌: " + name) in note:
            ok = True
            break
        if listing_count(c) > before:
            ok = True
            break
    after = listing_count(c)
    click_btn(c, "取消")
    return {"item": name, "qty": qty, "price": price_m.group(1) if price_m else None, "ok": ok,
            "listings": "%s->%s" % (before, after)}


def main():
    global PORT
    if "--port" in sys.argv:
        i = sys.argv.index("--port")
        PORT = int(sys.argv[i + 1])
        del sys.argv[i:i + 2]
    names = [x.strip() for x in sys.argv[1].split(",") if x.strip()]
    page = cdp.pick_page(PORT)
    c = cdp.CDP(page["webSocketDebuggerUrl"], timeout=45)
    ensure_market(c)
    done = 0
    for n in names:
        try:
            r = sell_one(c, n)
        except Exception as exc:
            r = {"item": n, "error": str(exc)[:90]}
        print(json.dumps(r, ensure_ascii=False), flush=True)
        done += 1 if r.get("ok") else 0
        time.sleep(0.3)
    c.close()
    print("DONE ok=%d/%d" % (done, len(names)))


if __name__ == "__main__":
    main()
